"""Scoring: exact match for single answers, exact-set match and F1 for set answers."""

from __future__ import annotations

from collections.abc import Sequence


def set_f1(pred: Sequence[str], gold: Sequence[str]) -> float:
    p, g = set(pred), set(gold)
    if not p and not g:
        return 1.0
    if not p or not g:
        return 0.0
    tp = len(p & g)
    if tp == 0:
        return 0.0
    precision, recall = tp / len(p), tp / len(g)
    return 2 * precision * recall / (precision + recall)


def exact_set(pred: Sequence[str], gold: Sequence[str]) -> bool:
    return set(pred) == set(gold)


def exact_single(pred: Sequence[str], gold: Sequence[str]) -> bool:
    return len(pred) >= 1 and len(gold) == 1 and pred[0] == gold[0]


def score(pred: Sequence[str], gold: Sequence[str], is_set: bool) -> dict[str, float | bool]:
    """Primary metric `correct`: exact-set for sets, exact match otherwise. F1 for both."""
    correct = exact_set(pred, gold) if is_set else exact_single(pred, gold)
    return {"correct": bool(correct), "f1": set_f1(pred[: None if is_set else 1], gold)}
