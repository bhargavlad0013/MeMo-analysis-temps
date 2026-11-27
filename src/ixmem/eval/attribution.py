"""Failure attribution from oracle traces: the first wrong memory step of each wrong answer.

Labels: fwd_wrong, bwd_missing, bwd_extra, set_op (memory steps all right but answer wrong: should be
zero; a sanity check), over_budget (plan needs more calls than max_turns; not a memory failure).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ixmem.questions.plans import MEMORY_OPS, execute
from ixmem.world.compose import KB

LABELS = ("fwd_wrong", "bwd_missing", "bwd_extra", "set_op", "over_budget")


def gold_step_outputs(kb: KB, plan: list[dict]) -> list[list[str]]:
    def step(op: str, rel: str, arg: str) -> list[str]:
        if op == "fwd":
            v = kb.fwd(arg, rel)
            return [v] if v is not None else []
        return list(kb.bwd(rel, arg))

    return execute(plan, step)


def label_failure(question: dict[str, Any], trace: dict[str, Any], gold_steps: list[list[str]]) -> str:
    if trace["over_budget"]:
        return "over_budget"
    outputs = trace["step_outputs"]
    for k, step in enumerate(question["plan"]):
        if step["op"] not in MEMORY_OPS:
            continue
        pred, gold = set(outputs[k]), set(gold_steps[k])
        if pred == gold:
            continue
        if step["op"] == "fwd":
            return "fwd_wrong"
        return "bwd_missing" if gold - pred else "bwd_extra"
    return "set_op"


def attribute(kb: KB, questions: list[dict], traces: list[dict], correct: list[bool]) -> dict[str, Any]:
    """Counts per label (overall and per type) over the wrong answers."""
    by_type: dict[str, Counter] = defaultdict(Counter)
    total: Counter = Counter()
    for q, t, ok in zip(questions, traces, correct, strict=True):
        if ok:
            continue
        lab = label_failure(q, t, gold_step_outputs(kb, q["plan"]))
        by_type[q["type"]][lab] += 1
        total[lab] += 1
    return {
        "total_wrong": sum(1 for c in correct if not c),
        "labels": {lab: total.get(lab, 0) for lab in LABELS},
        "by_type": {qt: {lab: c.get(lab, 0) for lab in LABELS} for qt, c in sorted(by_type.items())},
    }
