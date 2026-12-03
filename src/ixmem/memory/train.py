"""Memory training (SPEC.md §4.4): causal LM on cards, streamed from JSONL, early stopping on the
train-phrasing forward probe, OOM fallback (halve micro-batch, double accumulation)."""

from __future__ import annotations

import json
import logging
import math
import random
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F

from ixmem.cards.encode import encode_card
from ixmem.config import ModelConfig, TrainConfig
from ixmem.eval.parse import NameIndex
from ixmem.eval.probes import accuracy, forward_items, run_items, sample_facts
from ixmem.memory.card_probe import sample_card_probe, score_card_probe
from ixmem.memory.infer import HFMemory
from ixmem.memory.model import (
    DTYPES,
    backbone_and_head,
    build_model,
    load_trainable_state,
    resolve_device,
    resolve_precision,
    save_checkpoint,
    trainable_state,
)
from ixmem.utils.io import jsonl_line_offsets, read_jsonl_at, write_json
from ixmem.utils.seed import derive_seed, seed_everything
from ixmem.utils.tok import get_tokenizer
from ixmem.world.compose import KB

log = logging.getLogger(__name__)


# ---------------------------------------------------------------- data


def card_lengths(path: Path, offsets: list[int]) -> list[int]:
    lengths = []
    with path.open("rb") as f:
        for off in offsets:
            lengths.append(read_jsonl_at(f, off)["n_tokens"])
    return lengths


def epoch_batches(
    lengths: list[int], micro_batch: int, token_cap: int, sort_window: int, seed: int, max_seq_len: int
) -> list[list[int]]:
    """Seeded per-epoch plan of micro-batches (lists of card indices).

    Shuffle all cards, sort by length inside windows, cut batches of <= micro_batch cards whose padded size
    (n x longest) stays under token_cap (a single over-long card forms its own batch), shuffle batch order.
    """
    r = random.Random(seed)
    order = list(range(len(lengths)))
    r.shuffle(order)
    batches: list[list[int]] = []
    for w in range(0, len(order), sort_window):
        window = sorted(order[w : w + sort_window], key=lambda i: lengths[i])
        cur: list[int] = []
        cur_max = 0
        for i in window:
            n = min(lengths[i], max_seq_len)
            new_max = max(cur_max, n)
            if cur and (len(cur) + 1 > micro_batch or (len(cur) + 1) * new_max > token_cap):
                batches.append(cur)
                cur, new_max = [], n
            cur.append(i)
            cur_max = new_max
        if cur:
            batches.append(cur)
    r.shuffle(batches)
    return batches


def collate(
    tok: Any, cards: list[dict], max_seq_len: int, loss_on_statement_all: bool
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, int]:
    """Right-padded input ids, attention mask, loss mask; returns number of truncated cards too."""
    encs, truncated = [], 0
    for c in cards:
        ids, mask = encode_card(tok, c, loss_on_statement_all)
        if len(ids) > max_seq_len:
            ids, mask, truncated = ids[:max_seq_len], mask[:max_seq_len], truncated + 1
        encs.append((ids, mask))
    width = max(len(ids) for ids, _ in encs)
    input_ids = torch.full((len(encs), width), tok.pad_token_id, dtype=torch.long)
    attn = torch.zeros((len(encs), width), dtype=torch.long)
    lmask = torch.zeros((len(encs), width), dtype=torch.bool)
    for row, (ids, mask) in enumerate(encs):
        input_ids[row, : len(ids)] = torch.tensor(ids)
        attn[row, : len(ids)] = 1
        lmask[row, : len(ids)] = torch.tensor(mask, dtype=torch.bool)
    return input_ids, attn, lmask, truncated


def stream_batches(path: Path, offsets: list[int], plan: list[list[int]]) -> Iterator[list[dict]]:
    with path.open("rb") as f:
        for batch in plan:
            yield [read_jsonl_at(f, offsets[i]) for i in batch]


# ---------------------------------------------------------------- loss


def target_loss(model: Any, input_ids: torch.Tensor, attn: torch.Tensor, lmask: torch.Tensor) -> torch.Tensor:
    """Next-token cross-entropy computed only at target positions (logits never materialized elsewhere)."""
    body, head = backbone_and_head(model)
    hidden = body(input_ids=input_ids, attention_mask=attn).last_hidden_state
    tgt = lmask[:, 1:]
    h = hidden[:, :-1][tgt]
    y = input_ids[:, 1:][tgt]
    logits = head(h).float()
    return F.cross_entropy(logits, y)


# ---------------------------------------------------------------- probe


def make_train_probe(kb: KB, tc: TrainConfig, seed: int) -> list[dict]:
    """Train-phrasing (template set A) forward probe on a seeded fact sample."""
    facts = sample_facts(kb, None, tc.probe_n_facts, derive_seed(seed, "train-probe"))
    return forward_items(kb, facts, "A")


def probe_accuracy(
    model, tok, device, items, index, batch_size, mnt_single: int = 16, amp_dtype=None
) -> float:
    mem = HFMemory(model, tok, device, batch_size)
    with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=amp_dtype is not None):
        return accuracy(run_items(mem, items, index, mnt_single, 96))


# ---------------------------------------------------------------- train loop


def train_memory(
    mcfg: ModelConfig, cards_file: Path, kb: KB, out_dir: Path, seed: int, mnt_single: int = 16
) -> dict[str, Any]:
    """Train on one cards file; write train_log.jsonl, checkpoints and train_summary.json into out_dir."""
    tc = mcfg.train
    seed_everything(derive_seed(seed, "torch"))
    device = resolve_device(tc.device)
    precision = resolve_precision(tc.precision, device)
    tok = get_tokenizer(mcfg.tokenizer)
    model = build_model(mcfg, derive_seed(seed, "init")).to(device)
    model.train()
    index = NameIndex(kb.entities)
    probe = make_train_probe(kb, tc, seed)
    card_probe = (
        sample_card_probe(cards_file, tc.probe_n_per_kind, derive_seed(seed, "card-probe"))
        if tc.stop_probe == "all_kinds"
        else None
    )
    best_kinds: dict[str, float] = {}

    offsets = jsonl_line_offsets(cards_file)
    lengths = card_lengths(cards_file, offsets)
    micro_batch, grad_accum = tc.micro_batch, tc.grad_accum

    def plan_for(epoch: int) -> list[list[int]]:
        return epoch_batches(
            lengths, micro_batch, micro_batch * tc.seq_len, tc.sort_window, derive_seed(seed, "epoch", epoch),
            tc.max_seq_len,
        )  # fmt: skip

    steps_per_epoch = math.ceil(len(plan_for(0)) / grad_accum)
    max_epochs = tc.fixed_epochs or tc.max_epochs  # fixed_epochs: equal-epoch control, no early stopping
    total_steps = max(1, steps_per_epoch * max_epochs)
    warmup = max(1, int(tc.warmup_frac * total_steps))
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=tc.lr, weight_decay=tc.weight_decay, fused=device.type == "cuda")

    def lr_at(step: int) -> float:
        if step < warmup:
            return tc.lr * (step + 1) / warmup
        prog = min(1.0, (step - warmup) / max(1, total_steps - warmup))
        return tc.lr * 0.5 * (1 + math.cos(math.pi * prog))

    use_amp = precision in ("fp16", "bf16")
    scaler = torch.amp.GradScaler("cuda", enabled=precision == "fp16")
    amp_dtype = DTYPES[precision] if use_amp else None
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)

    log_path = out_dir / "train_log.jsonl"
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path.write_text("", encoding="utf-8")
    events: list[dict] = []
    best = {"acc": -1.0, "epoch": -1, "state": None}
    history: list[float] = []
    step, epoch, stop_reason, n_truncated = 0, 0, "max_epochs", 0
    t_start = time.time()

    while epoch < max_epochs:
        t0 = time.time()
        try:
            loss_sum, loss_n, tokens_seen = 0.0, 0, 0
            opt.zero_grad(set_to_none=True)
            plan = plan_for(epoch)
            for bi, cards in enumerate(stream_batches(cards_file, offsets, plan)):
                input_ids, attn, lmask, tr = collate(tok, cards, tc.max_seq_len, tc.loss_on_statement_all)
                n_truncated += tr if epoch == 0 else 0
                input_ids, attn, lmask = input_ids.to(device), attn.to(device), lmask.to(device)
                with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=use_amp):
                    loss = target_loss(model, input_ids, attn, lmask)
                scaler.scale(loss / grad_accum).backward()
                loss_sum += loss.item()
                loss_n += 1
                tokens_seen += int(attn.sum())
                if (bi + 1) % grad_accum == 0 or bi + 1 == len(plan):
                    for g in opt.param_groups:
                        g["lr"] = lr_at(step)
                    scaler.unscale_(opt)
                    torch.nn.utils.clip_grad_norm_(params, tc.max_grad_norm)
                    scaler.step(opt)
                    scaler.update()
                    opt.zero_grad(set_to_none=True)
                    step += 1
        except torch.cuda.OutOfMemoryError:
            opt.zero_grad(set_to_none=True)
            torch.cuda.empty_cache()
            if micro_batch // 2 < tc.min_micro_batch:
                raise
            micro_batch, grad_accum = micro_batch // 2, grad_accum * 2
            ev = {"event": "oom", "epoch": epoch, "micro_batch": micro_batch, "grad_accum": grad_accum}
            log.warning(
                "CUDA OOM: retrying epoch %d with micro_batch=%d grad_accum=%d",
                epoch,
                micro_batch,
                grad_accum,
            )
            events.append(ev)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(ev) + "\n")
            continue

        t_probe = time.time()
        fwd_acc = probe_accuracy(model, tok, device, probe, index, tc.probe_batch_size, mnt_single, amp_dtype)
        kind_acc: dict[str, float] = {}
        if card_probe is not None:
            mem = HFMemory(model, tok, device, tc.probe_batch_size)
            with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=amp_dtype is not None):
                kind_acc = score_card_probe(mem, card_probe, mnt_single, tc.probe_max_new_tokens_list)
            # all_kinds: progress = mean over kinds; target reached only when EVERY kind reaches it
            acc = sum(kind_acc.values()) / len(kind_acc)
            reached = min(kind_acc.values()) >= tc.early_stop_target
        else:
            acc, reached = fwd_acc, fwd_acc >= tc.early_stop_target
        history.append(acc)
        rec = {
            "epoch": epoch,
            "loss": loss_sum / max(1, loss_n),
            "train_probe_acc": acc,
            "train_probe_fwd_facts": fwd_acc,
            "train_probe_kinds": kind_acc,
            "probe_time_s": round(time.time() - t_probe, 2),
            "lr": lr_at(step),
            "step": step,
            "tokens_seen": tokens_seen,
            "epoch_time_s": round(time.time() - t0, 2),
            "micro_batch": micro_batch,
            "grad_accum": grad_accum,
            "peak_vram_gb": _peak_vram(device),
        }
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        log.info(
            "epoch %d loss %.4f probe %.3f %s (%.1fs)", epoch, rec["loss"], acc,
            {k: round(v, 3) for k, v in kind_acc.items()}, rec["epoch_time_s"],
        )  # fmt: skip
        if acc > best["acc"] + 1e-9 or tc.fixed_epochs:  # fixed epochs: keep the last epoch
            best = {"acc": acc, "epoch": epoch, "state": trainable_state(model, DTYPES[tc.save_dtype])}
            best_kinds = kind_acc
        epoch += 1
        if tc.fixed_epochs:
            stop_reason = "fixed_epochs"
            continue
        if reached:
            stop_reason = "target"
            break
        if len(history) > tc.plateau_patience:
            recent_best = max(history[-tc.plateau_patience :])
            if recent_best < max(history[: -tc.plateau_patience]) + tc.plateau_min_delta:
                stop_reason = "plateau"
                break

    train_time = time.time() - t_start
    final_epoch = epoch - 1
    meta = {"seed": seed, "cards_file": str(cards_file)}
    if best["epoch"] != final_epoch:
        save_checkpoint(model, out_dir / "ckpt_final", mcfg, tc.save_dtype, meta | {"epoch": final_epoch})
        model.to(torch.float32)
        load_trainable_state(model, best["state"])
    else:
        write_json(out_dir / "ckpt_final" / "final.json", {"same_as": "ckpt_best", "epoch": final_epoch})
    save_checkpoint(model, out_dir / "ckpt_best", mcfg, tc.save_dtype, meta | {"epoch": best["epoch"]})
    summary = {
        "epochs": epoch,
        "best_epoch": best["epoch"],
        "best_train_probe_acc": best["acc"],
        "best_train_probe_kinds": best_kinds,
        "stop_probe": tc.stop_probe,
        "final_train_probe_acc": history[-1] if history else None,
        "train_probe_history": history,
        "stop_reason": stop_reason,
        "train_time_s": round(train_time, 1),
        "peak_vram_gb": _peak_vram(device),
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
        "precision": precision,
        "micro_batch_final": micro_batch,
        "grad_accum_final": grad_accum,
        "oom_events": events,
        "truncated_cards": n_truncated,
        "n_cards": len(offsets),
        "tokens_per_epoch": sum(lengths),
        "optimizer_steps": step,
    }
    write_json(out_dir / "train_summary.json", summary)
    del model, opt
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return summary


def _peak_vram(device: torch.device) -> float | None:
    if device.type != "cuda":
        return None
    return round(torch.cuda.max_memory_allocated(device) / 1024**3, 3)
