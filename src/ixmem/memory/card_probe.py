"""All-kinds train-phrasing probe: sample QA cards of every kind a condition trains on (forward, backward,
join) and check that the memory reproduces their answers. Used for early stopping when
`train.stop_probe = all_kinds`, so backward and join cards are trained to the same standard as forward facts.

Scoring is an exact match of the normalized name set (order-free), so no entity typing is needed.
"""

from __future__ import annotations

import random
from collections import defaultdict
from pathlib import Path
from typing import Any

from ixmem.eval.parse import normalize_name, split_list
from ixmem.utils.io import iter_jsonl

LIST_KINDS = ("backward",)
LIST_JOIN_KINDS = ("intersect", "shared")


def probe_kind(card: dict[str, Any]) -> str:
    return card["kind"]  # forward | backward | join


def is_list_card(card: dict[str, Any]) -> bool:
    return card["kind"] in LIST_KINDS or card.get("join_kind") in LIST_JOIN_KINDS


def sample_card_probe(cards_file: Path, n_per_kind: int, seed: int) -> dict[str, list[dict[str, Any]]]:
    """Seeded sample of up to n_per_kind QA cards per kind (streamed; reservoir sampling)."""
    r = random.Random(seed)
    res: dict[str, list[dict]] = defaultdict(list)
    seen: dict[str, int] = defaultdict(int)
    for c in iter_jsonl(cards_file):
        if c["form"] != "qa":
            continue
        k = probe_kind(c)
        seen[k] += 1
        item = {"prompt": c["prompt"], "answer": c["answer"], "is_set": is_list_card(c), "kind": k}
        if len(res[k]) < n_per_kind:
            res[k].append(item)
        else:
            j = r.randrange(seen[k])
            if j < n_per_kind:
                res[k][j] = item
    return dict(res)


def name_set(text: str) -> frozenset[str]:
    return frozenset(normalize_name(x) for x in split_list(text))


def score_card_probe(
    memory: Any, items: dict[str, list[dict]], mnt_single: int, mnt_list: int
) -> dict[str, float]:
    """Accuracy per kind: predicted name set == gold name set."""
    out: dict[str, float] = {}
    for kind, its in items.items():
        correct = 0
        for is_set, mnt in ((False, mnt_single), (True, mnt_list)):
            sub = [it for it in its if it["is_set"] == is_set]
            if not sub:
                continue
            raws = memory.ask_batch([it["prompt"] for it in sub], mnt)
            correct += sum(name_set(raw) == name_set(it["answer"]) for it, raw in zip(sub, raws, strict=True))
        out[kind] = correct / len(its) if its else 0.0
    return out
