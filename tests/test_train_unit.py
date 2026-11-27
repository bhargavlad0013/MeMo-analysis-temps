"""Training building blocks on CPU: model build (with checkpointing), batching plan, target-only loss."""

from __future__ import annotations

import torch

from ixmem.config import load_model_config
from ixmem.memory.model import build_model
from ixmem.memory.train import collate, epoch_batches, target_loss
from ixmem.utils.tok import get_tokenizer


def _tiny_cfg(checkpointing: bool):
    m = load_model_config("configs/model/gpt2_scratch.yaml")
    sc = m.scratch.model_copy(update={"n_layer": 1, "n_embd": 32, "n_head": 2})
    tc = m.train.model_copy(update={"gradient_checkpointing": checkpointing})
    return m.model_copy(update={"scratch": sc, "train": tc})


def test_build_with_checkpointing_and_step():
    cfg = _tiny_cfg(True)
    model = build_model(cfg, seed=0)
    model.train()
    tok = get_tokenizer(cfg.tokenizer)
    cards = [
        {"form": "qa", "prompt": "Q: Where was Ab Cd born? A:", "answer": "Efg", "text": ""},
        {"form": "statement", "prompt": "", "answer": "Efg", "text": "Ab Cd was born in Efg."},
    ]
    ids, attn, lmask, truncated = collate(tok, cards, 1024, True)
    assert truncated == 0 and lmask[0].sum() < attn[0].sum()  # QA: loss only on answer tokens
    loss = target_loss(model, ids, attn, lmask)
    loss.backward()
    assert torch.isfinite(loss)
    assert any(p.grad is not None for p in model.parameters())


def test_epoch_batches_respects_caps_and_seed():
    lengths = [10] * 50 + [300] * 3
    plan = epoch_batches(lengths, micro_batch=8, token_cap=8 * 96, sort_window=512, seed=1, max_seq_len=1024)
    assert sorted(i for b in plan for i in b) == list(range(len(lengths)))
    for b in plan:
        assert len(b) <= 8
        assert len(b) == 1 or len(b) * max(lengths[i] for i in b) <= 8 * 96
    assert plan == epoch_batches(lengths, 8, 8 * 96, 512, 1, 1024)
    assert plan != epoch_batches(lengths, 8, 8 * 96, 512, 2, 1024)
