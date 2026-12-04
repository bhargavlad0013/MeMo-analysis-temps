"""Evaluate one trained run: reasoners x max_turns, probes, failure attribution, error model.

Writes predictions.jsonl (every trace), probes.json and finally metrics.json (its presence marks the run
done). Every number in metrics.json is computed here from traces; nothing is typed by hand.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import torch

from ixmem.config import ResolvedExp
from ixmem.eval.attribution import attribute, gold_step_outputs
from ixmem.eval.error_model import error_model_table
from ixmem.eval.error_model_v2 import error_model_v2, multistep_mae
from ixmem.eval.parse import NameIndex
from ixmem.eval.probes import (
    backward_items,
    forward_items,
    run_items,
    sample_facts,
    summarize_backward,
    summarize_forward,
)
from ixmem.eval.score import score
from ixmem.utils.io import read_json, read_jsonl, write_json, write_jsonl
from ixmem.utils.runs import make_run_id
from ixmem.utils.seed import derive_seed
from ixmem.world.compose import KB

log = logging.getLogger(__name__)
FILTER_TURNS = 1000  # filter plans are reported without a turn limit; their mean call counts are reported too


def score_traces(questions: list[dict], traces: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    """Per-question scores and per-type summary {type: {acc, f1, n}}."""
    rows, by_type = [], defaultdict(list)
    for q, t in zip(questions, traces, strict=True):
        s = score(t["answer"], q["answer"], q["answer_is_set"])
        rows.append(s)
        by_type[q["type"]].append(s)
    summary = {
        qt: {
            "acc": sum(s["correct"] for s in v) / len(v),
            "f1": sum(s["f1"] for s in v) / len(v),
            "n": len(v),
        }
        for qt, v in sorted(by_type.items())
    }
    return rows, summary


def run_probes(kb: KB, memory: Any, resolved: ResolvedExp, side: str) -> tuple[dict, list[dict]]:
    ec = resolved.exp.eval
    index = NameIndex(kb.entities)
    facts = sample_facts(kb, ec.probe_n_per_relation, None, derive_seed(resolved.world.seed, "test-probe"))
    f_items = forward_items(kb, facts, side)
    b_items = backward_items(kb, side)
    f_res = run_items(memory, f_items, index, ec.max_new_tokens_single, ec.max_new_tokens_list)
    b_res = run_items(memory, b_items, index, ec.max_new_tokens_single, ec.max_new_tokens_list)
    summary = {
        "forward": summarize_forward(f_items, f_res),
        "backward": summarize_backward(b_items, b_res, ec.listlen_bins),
    }
    details = [
        {"side": side, **{k: it[k] for k in ("kind", "relation", "prompt", "gold")}, "list_len": it.get("list_len"),
         **{k: r[k] for k in ("raw", "parsed", "correct", "f1", "truncated")}}
        for it, r in zip(f_items + b_items, f_res + b_res, strict=True)
    ]  # fmt: skip
    return summary, details


def evaluate_run(resolved: ResolvedExp, condition: str, seed: int, rd: Path) -> Path:
    from ixmem.cards.build import budget_path
    from ixmem.memory.infer import HFMemory
    from ixmem.memory.model import DTYPES, load_checkpoint, resolve_device, resolve_precision
    from ixmem.reasoner.base import AskCache
    from ixmem.reasoner.direct import DirectReasoner
    from ixmem.reasoner.oracle import OracleReasoner
    from ixmem.reasoner.oracle_filter import FilterReasoner
    from ixmem.utils.tok import get_tokenizer

    t0 = time.time()
    ec = resolved.exp.eval
    mcfg = resolved.model
    device = resolve_device(mcfg.train.device)
    precision = resolve_precision(mcfg.train.precision, device)
    dtype = DTYPES[precision] if device.type == "cuda" else torch.float32
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    model = load_checkpoint(rd / "ckpt_best", mcfg, device, dtype)
    tok = get_tokenizer(mcfg.tokenizer)
    memory = AskCache(HFMemory(model, tok, device, ec.batch_size))

    kb = KB.load(resolved.world.out_dir)
    questions = read_jsonl(resolved.world.out_dir / "questions" / "test.jsonl")
    gold_steps = [gold_step_outputs(kb, q["plan"]) for q in questions]

    reasoners = []
    for name in ec.reasoners:
        if name == "oracle":
            reasoners.append(OracleReasoner(kb, ec.max_new_tokens_single, ec.max_new_tokens_list))
        elif name == "direct":
            reasoners.append(DirectReasoner(kb, ec.max_new_tokens_single, ec.max_new_tokens_list))
        else:
            log.warning("reasoner %s is a stub in this build; skipped", name)

    accuracy: dict[str, dict[str, dict[str, dict]]] = defaultdict(lambda: defaultdict(dict))
    attribution: dict[str, Any] = {}
    error_model: dict[str, Any] = {}
    truncation: dict[str, int] = defaultdict(int)
    predictions: list[dict] = []
    oracle_at_attr: list[bool] | None = None
    for reasoner in reasoners:
        for T in ec.max_turns:
            traces = reasoner.answer_batch(questions, memory, T)
            rows, summary = score_traces(questions, traces)
            for qt, v in summary.items():
                accuracy[qt][reasoner.name][str(T)] = v
            correct = [r["correct"] for r in rows]
            if reasoner.name == "oracle":
                attribution[str(T)] = attribute(kb, questions, traces, correct)
                if ec.attribution_turns == T:
                    oracle_at_attr = correct
            for q, t, r in zip(questions, traces, rows, strict=True):
                truncation[f"{reasoner.name}_T{T}"] += sum(bool(c.get("truncated")) for c in t["calls"])
                predictions.append(
                    {"id": f"{q['id']}|{reasoner.name}|T{T}", "question_id": q["id"], "type": q["type"],
                     "reasoner": reasoner.name, "max_turns": T, "calls": t["calls"], "answer": t["answer"],
                     "gold": q["answer"], "correct": r["correct"], "f1": r["f1"], "over_budget": t["over_budget"]}
                )  # fmt: skip
    # database-style filter plans for set questions (evaluation-only), turn budget effectively unlimited
    filt = FilterReasoner(kb, ec.max_new_tokens_single, ec.max_new_tokens_list)
    f_traces = filt.answer_batch(questions, memory, FILTER_TURNS)
    f_rows, f_summary = score_traces(questions, f_traces)
    for qt, v in f_summary.items():
        accuracy[qt][filt.name][str(FILTER_TURNS)] = v
    for q, t, r in zip(questions, f_traces, f_rows, strict=True):
        predictions.append(
            {"id": f"{q['id']}|{filt.name}|T{FILTER_TURNS}", "question_id": q["id"], "type": q["type"],
             "reasoner": filt.name, "max_turns": FILTER_TURNS, "calls": t["calls"], "answer": t["answer"],
             "gold": q["answer"], "correct": r["correct"], "f1": r["f1"], "over_budget": t["over_budget"]}
        )  # fmt: skip
    write_jsonl(rd / "predictions.jsonl", predictions)
    mean_calls: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for p in predictions:
        if p["max_turns"] in (max(ec.max_turns), FILTER_TURNS):
            mean_calls[p["reasoner"]][p["type"]].append(len(p["calls"]))
    mean_calls_out = {r: {t: sum(v) / len(v) for t, v in d.items()} for r, d in mean_calls.items()}

    # dev split: oracle traces at T = 4 calibrate error model v2 (no test information)
    dev_qs = read_jsonl(resolved.world.out_dir / "questions" / "dev.jsonl")
    dev_traces = OracleReasoner(kb, ec.max_new_tokens_single, ec.max_new_tokens_list).answer_batch(
        dev_qs, memory, ec.attribution_turns
    )
    dev_rows, dev_summary = score_traces(dev_qs, dev_traces)
    write_jsonl(rd / "predictions_dev.jsonl", [
        {"id": f"{q['id']}|oracle|T{ec.attribution_turns}", "question_id": q["id"], "type": q["type"],
         "calls": t["calls"], "step_outputs": t["step_outputs"], "answer": t["answer"], "gold": q["answer"],
         "correct": r["correct"]}
        for q, t, r in zip(dev_qs, dev_traces, dev_rows, strict=True)
    ])  # fmt: skip
    dev_gold = [gold_step_outputs(kb, q["plan"]) for q in dev_qs]

    probes_b, details_b = run_probes(kb, memory, resolved, "B")
    probes_a, details_a = run_probes(kb, memory, resolved, "A")
    write_jsonl(rd / "probes.jsonl", details_b + details_a)
    error_model_2: dict[str, Any] = {}
    if oracle_at_attr is not None:
        error_model = error_model_table(questions, gold_steps, oracle_at_attr, probes_b, ec.listlen_bins)
        error_model["mean_abs_error_multistep"] = multistep_mae(error_model["by_type"])
        error_model_2 = error_model_v2(
            (dev_qs, dev_traces, dev_gold), questions, gold_steps, oracle_at_attr, probes_b, ec.listlen_bins
        )

    budget = read_json(budget_path(resolved, seed))
    train = read_json(rd / "train_summary.json")
    metrics = {
        "run_id": make_run_id(resolved, condition, seed),
        "exp": resolved.exp.name,
        "condition": condition,
        "seed": seed,
        "model": mcfg.name,
        "world": resolved.world.name,
        "n_test_questions": len(questions),
        "accuracy": {qt: dict(v) for qt, v in accuracy.items()},
        "probes": {"B": probes_b, "A": probes_a},
        "budget": {k: budget[condition][k] for k in ("tokens", "cards", "generator_calls", "by_kind", "ratio_to_B1")}
        | {"B0": budget["B0"], "B1": budget["B1"], "join_budget_multiplier": budget.get("join_budget_multiplier"),
           "join_compositions": budget[condition].get("join_compositions")},
        "coverage": budget[condition]["coverage"],
        "failure_attribution": attribution,
        "error_model": error_model,
        "error_model_v2": error_model_2,
        "mean_memory_calls": mean_calls_out,
        "dev_oracle_accuracy": {qt: v["acc"] for qt, v in dev_summary.items()},
        "truncated_generations": dict(truncation),
        "train": {k: train[k] for k in ("epochs", "best_epoch", "best_train_probe_acc", "stop_reason",
                                        "train_time_s", "peak_vram_gb", "precision", "gpu_name", "tokens_per_epoch",
                                        "oom_events", "micro_batch_final", "grad_accum_final")}
        | {k: train.get(k) for k in ("stop_probe", "best_train_probe_kinds")},
        "eval": {"time_s": round(time.time() - t0, 1), "memory_queries": memory.memory.calls,
                 "peak_vram_gb": round(torch.cuda.max_memory_allocated(device) / 1024**3, 3)
                 if device.type == "cuda" else None, "precision": precision if device.type == "cuda" else "fp32"},
    }  # fmt: skip
    write_json(rd / "metrics.json", metrics)
    del model
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return rd / "metrics.json"
