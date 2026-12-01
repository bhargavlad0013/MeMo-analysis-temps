"""A simple error model (SPEC.md §4.8): predicted oracle accuracy = product over a question's memory steps
of the measured probe accuracy for that step (p_f per relation for forward steps; exact-set p_i per
relation and list-length bin for backward steps). Averaged per question type, compared with observed."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ixmem.questions.plans import MEMORY_OPS
from ixmem.world.stats import bin_label


def step_probability(op: str, relation: str, list_len: int, probes: dict[str, Any], bins: list[int]) -> float:
    if op == "fwd":
        rel = probes["forward"]["by_relation"].get(relation)
        return rel["acc"] if rel else probes["forward"]["overall"]
    b = bin_label(max(1, list_len), bins)
    cells = probes["backward"]["by_relation_bin"].get(relation, {})
    if b in cells:
        return cells[b]["exact"]
    if b in probes["backward"]["by_bin"]:  # relation has no list of that length: pool relations
        return probes["backward"]["by_bin"][b]["exact"]
    return probes["backward"]["overall"]["exact"]


def predict_question(question: dict, gold_steps: list[list[str]], probes: dict, bins: list[int]) -> float:
    p = 1.0
    for k, step in enumerate(question["plan"]):
        if step["op"] in MEMORY_OPS:
            p *= step_probability(step["op"], step["relation"], len(gold_steps[k]), probes, bins)
    return p


def error_model_table(
    questions: list[dict],
    gold_steps: list[list[list[str]]],
    observed: list[bool],
    probes: dict,
    bins: list[int],
) -> dict[str, Any]:
    """Per type: mean predicted vs observed oracle accuracy and absolute error."""
    pred_by: dict[str, list[float]] = defaultdict(list)
    obs_by: dict[str, list[bool]] = defaultdict(list)
    for q, gs, ok in zip(questions, gold_steps, observed, strict=True):
        pred_by[q["type"]].append(predict_question(q, gs, probes, bins))
        obs_by[q["type"]].append(ok)
    table = {}
    for t in sorted(pred_by):
        pred = sum(pred_by[t]) / len(pred_by[t])
        obs = sum(obs_by[t]) / len(obs_by[t])
        table[t] = {"predicted": pred, "observed": obs, "abs_error": abs(pred - obs), "n": len(obs_by[t])}
    errs = [v["abs_error"] for v in table.values()]
    return {"by_type": table, "mean_abs_error": sum(errs) / len(errs) if errs else None}
