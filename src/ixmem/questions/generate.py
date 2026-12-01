"""Sample dev/test questions per type with gold answers and plans (SPEC.md §4.3).

Phrasing uses template set B only. Dev and test never share a composition id (leakage rule 4).
Questions are seeded by the world seed so every condition and run seed sees the same test set.
"""

from __future__ import annotations

import logging
import random
from pathlib import Path

from ixmem.cards.render import outer_templates, render
from ixmem.config import WorldConfig
from ixmem.questions.plans import n_memory_calls, plan_for
from ixmem.questions.types import STEP_COUNTS, Question
from ixmem.utils.io import ensure_dir, write_jsonl
from ixmem.utils.seed import rng
from ixmem.world.compose import (
    CHAIN2_PATHS,
    CHAIN3_PATHS,
    KB,
    Composition,
    iter_bwd1,
    iter_chain,
    iter_fwd1,
    iter_intersect,
    iter_shared,
    sample_compare,
)

log = logging.getLogger(__name__)


def candidates(kb: KB, qtype: str, cfg: WorldConfig, n_needed: int, r: random.Random) -> list[Composition]:
    """Valid compositions of one type (non-empty answers), in seeded random order, preferred first."""
    if qtype == "compare":
        return sample_compare(kb, n_needed, r, cfg.questions.compare_relation)
    pool = {
        "fwd1": lambda: list(iter_fwd1(kb)),
        "bwd1": lambda: list(iter_bwd1(kb)),
        "chain2": lambda: list(iter_chain(kb, CHAIN2_PATHS)),
        "chain3": lambda: list(iter_chain(kb, CHAIN3_PATHS)),
        "intersect": lambda: list(iter_intersect(kb)),
        "shared": lambda: list(iter_shared(kb, cfg.shared_relations)),
    }[qtype]()
    pool = [c for c in sorted(pool, key=lambda c: c.id) if c.answer]
    r.shuffle(pool)
    if qtype == "intersect":  # prefer answer sets of size 1..k (stable within each group)
        k = cfg.questions.intersect_preferred_max
        pool = [c for c in pool if len(c.answer) <= k] + [c for c in pool if len(c.answer) > k]
    return pool


def make_question(kb: KB, comp: Composition, qtype: str, split: str, idx: int, r: random.Random) -> Question:
    anchors = comp.anchors
    if qtype == "compare" and r.random() < 0.5:
        anchors = (comp.anchors[1], comp.anchors[0])
    n_tpl = len(outer_templates(comp, "B", "qa"))
    ti = r.randrange(n_tpl)
    rendered = render(kb, comp, "B", "qa", ti, anchors)
    plan = plan_for(comp, anchors)
    a, b = STEP_COUNTS[qtype]
    return {
        "id": f"{split}-{qtype}-{idx:04d}",
        "type": qtype,
        "split": split,
        "composition_id": comp.id,
        "question": rendered["question"],
        "prompt": rendered["prompt"],
        "answer": list(comp.answer),
        "answer_text": rendered["answer"],
        "answer_is_set": comp.answer_is_set,
        "answer_type": comp.answer_type,
        "plan": plan,
        "n_fwd": a,
        "n_bwd": b,
        "n_calls": n_memory_calls(plan),
        "template_index": ti,
        "anchors": list(anchors),
        "relations": list(comp.relations),
    }


def generate_questions(cfg: WorldConfig, kb: KB) -> dict[str, list[Question]]:
    qc = cfg.questions
    splits: dict[str, list[Question]] = {"dev": [], "test": []}
    for qtype in qc.types:
        r = rng(cfg.seed, "questions", qtype)
        n_test, n_dev = qc.n_test_per_type, qc.n_dev_per_type
        pool = candidates(kb, qtype, cfg, n_test + n_dev, r)
        if len(pool) < n_test + n_dev:
            log.warning("%s: only %d compositions for %d requested", qtype, len(pool), n_test + n_dev)
        test_comps = pool[:n_test]  # test first, so the test set is stable if n_dev changes
        dev_comps = pool[n_test : n_test + n_dev]
        qr = rng(cfg.seed, "questions", qtype, "render")
        splits["test"] += [make_question(kb, c, qtype, "test", i, qr) for i, c in enumerate(test_comps)]
        splits["dev"] += [make_question(kb, c, qtype, "dev", i, qr) for i, c in enumerate(dev_comps)]
    return splits


def generate_and_write(cfg: WorldConfig) -> Path:
    kb = KB.load(cfg.out_dir)
    out = ensure_dir(cfg.out_dir / "questions")
    for split, qs in generate_questions(cfg, kb).items():
        write_jsonl(out / f"{split}.jsonl", qs)
    return out
