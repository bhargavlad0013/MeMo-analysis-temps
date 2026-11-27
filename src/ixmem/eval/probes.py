"""Single-hop probes.

- Train-phrasing forward probe (template set A): early stopping; tells "never learned" from "can't recall
  under new phrasing".
- Test-side probes (template set B): p_f per relation; p_i per relation x list-length bin (exact-set, F1).
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

from ixmem.cards.templates import BACKWARD, FORWARD, LIST_SEP, fill, qa_prompt
from ixmem.eval.parse import NameIndex, parse_answer
from ixmem.eval.score import score
from ixmem.world.compose import KB
from ixmem.world.schema import RELATIONS
from ixmem.world.stats import bin_label


def sample_facts(kb: KB, n_per_relation: int | None, n_total: int | None, seed: int) -> list[dict[str, Any]]:
    """Seeded fact sample: up to n_per_relation per relation, or n_total overall (relation-stratified)."""
    r = random.Random(seed)
    by_rel: dict[str, list[dict]] = defaultdict(list)
    for f in kb.facts:
        by_rel[f["relation"]].append(f)
    if n_total is not None:
        per = max(1, n_total // len(by_rel))
        out = [f for rel in sorted(by_rel) for f in r.sample(by_rel[rel], min(per, len(by_rel[rel])))]
        return out[:n_total]
    assert n_per_relation is not None
    return [f for rel in sorted(by_rel) for f in r.sample(by_rel[rel], min(n_per_relation, len(by_rel[rel])))]


def forward_items(kb: KB, facts: list[dict[str, Any]], side: str) -> list[dict[str, Any]]:
    items = []
    for i, f in enumerate(facts):
        ts = FORWARD[f["relation"]][f"{side}_qa"]
        items.append(
            {
                "kind": "fwd",
                "relation": f["relation"],
                "fact_id": f["id"],
                "prompt": qa_prompt(fill(ts[i % len(ts)], s=kb.name(f["subject"]))),
                "gold": [f["object"]],
                "answer_type": RELATIONS[f["relation"]].object_type,
                "is_set": False,
            }
        )
    return items


def backward_items(kb: KB, side: str) -> list[dict[str, Any]]:
    items = []
    for r, rel in RELATIONS.items():
        if not rel.backward:
            continue
        ts = BACKWARD[r][f"{side}_qa"]
        for i, (v, subjects) in enumerate(kb.bwd_items(r)):
            items.append(
                {
                    "kind": "bwd",
                    "relation": r,
                    "value": v,
                    "prompt": qa_prompt(fill(ts[i % len(ts)], o=kb.name(v))),
                    "gold": list(subjects),
                    "gold_text": LIST_SEP.join(kb.name(s) for s in subjects),
                    "list_len": len(subjects),
                    "answer_type": rel.subject_type,
                    "is_set": True,
                }
            )
    return items


def run_items(
    memory: Any, items: list[dict[str, Any]], index: NameIndex, mnt_single: int, mnt_list: int
) -> list[dict]:
    """Ask every probe item; return per-item results (raw, parsed, correct, f1, truncated)."""
    results: list[dict] = [{} for _ in items]
    for is_set, mnt in ((False, mnt_single), (True, mnt_list)):
        idx = [i for i, it in enumerate(items) if it["is_set"] == is_set]
        if not idx:
            continue
        raws = memory.ask_batch([items[i]["prompt"] for i in idx], mnt)
        if hasattr(memory, "was_truncated"):  # AskCache keeps per-query truncation flags
            flags = [memory.was_truncated(items[i]["prompt"], mnt) for i in idx]
        else:
            flags = list(getattr(memory, "last_truncated", []))
            flags = flags if len(flags) == len(idx) else [False] * len(idx)
        for i, raw, fl in zip(idx, raws, flags, strict=True):
            it = items[i]
            parsed = parse_answer(raw, it["answer_type"], index, it["is_set"])
            s = score(parsed, it["gold"], it["is_set"])
            results[i] = {
                "raw": raw,
                "parsed": parsed,
                "correct": s["correct"],
                "f1": s["f1"],
                "truncated": fl,
            }
    return results


def accuracy(results: list[dict]) -> float:
    return sum(r["correct"] for r in results) / len(results) if results else 0.0


def summarize_forward(items: list[dict], results: list[dict]) -> dict[str, Any]:
    by_rel: dict[str, list[dict]] = defaultdict(list)
    for it, res in zip(items, results, strict=True):
        by_rel[it["relation"]].append(res)
    return {
        "overall": accuracy(results),
        "n": len(results),
        "by_relation": {r: {"acc": accuracy(v), "n": len(v)} for r, v in sorted(by_rel.items())},
    }


def summarize_backward(items: list[dict], results: list[dict], bins: list[int]) -> dict[str, Any]:
    cells: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    overall_bins: dict[str, list[dict]] = defaultdict(list)
    for it, res in zip(items, results, strict=True):
        b = bin_label(it["list_len"], bins)
        cells[it["relation"]][b].append(res)
        overall_bins[b].append(res)

    def cell(v: list[dict]) -> dict[str, float]:
        return {
            "exact": accuracy(v),
            "f1": sum(r["f1"] for r in v) / len(v),
            "n": len(v),
            "truncated": sum(bool(r.get("truncated")) for r in v),
        }

    return {
        "overall": {"exact": accuracy(results), "f1": sum(r["f1"] for r in results) / max(1, len(results))},
        "n": len(results),
        "by_bin": {b: cell(v) for b, v in overall_bins.items()},
        "by_relation_bin": {r: {b: cell(v) for b, v in d.items()} for r, d in sorted(cells.items())},
    }
