"""Training-token budgets per condition (SPEC.md §4.2). Tokens are counted with the memory's tokenizer
using exactly the encoding used in training (`cards/encode.py`)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ixmem.cards.encode import card_tokens


def annotate_tokens(tok: Any, cards: list[dict[str, Any]]) -> None:
    for c in cards:
        if "n_tokens" not in c:
            c["n_tokens"] = card_tokens(tok, c)


def total_tokens(cards: list[dict[str, Any]]) -> int:
    return sum(c["n_tokens"] for c in cards)


def summarize(cards: list[dict[str, Any]]) -> dict[str, Any]:
    by_kind: dict[str, dict[str, int]] = defaultdict(lambda: {"tokens": 0, "cards": 0})
    for c in cards:
        k = c["kind"] if c["kind"] != "join" else f"join:{c['policy']}"
        by_kind[k]["tokens"] += c["n_tokens"]
        by_kind[k]["cards"] += 1
    return {
        "tokens": total_tokens(cards),
        "cards": len(cards),
        "generator_calls": 0,  # templates; kept as a column for the real-data phase
        "by_kind": dict(sorted(by_kind.items())),
    }


def within(value: int, target: int, tol: float) -> bool:
    return abs(value - target) <= tol * target


def coverage(
    join_comp_ids: set[str], test_questions: list[dict[str, Any]], joinable: tuple[str, ...]
) -> dict:
    """Share of test questions whose composition appears in the join set (overall, joinable, per type)."""
    by_type: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for q in test_questions:
        hit = int(q["composition_id"] in join_comp_ids)
        by_type[q["type"]][0] += hit
        by_type[q["type"]][1] += 1

    def share(types: list[str]) -> float:
        n = sum(by_type[t][1] for t in types)
        return sum(by_type[t][0] for t in types) / n if n else 0.0

    return {
        "overall": share(list(by_type)),
        "joinable": share([t for t in by_type if t in joinable]),
        "by_type": {t: share([t]) for t in sorted(by_type)},
    }
