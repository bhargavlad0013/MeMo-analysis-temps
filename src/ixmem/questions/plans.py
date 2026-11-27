"""Typed plan steps and a pure plan executor.

Steps (JSON dicts):
  {"op": "fwd", "subject": REF, "relation": r}
  {"op": "bwd", "relation": r, "value": REF}
  {"op": "intersect", "a": i, "b": j}
  {"op": "minus", "a": i, "entity": REF}
  {"op": "compare", "a": i, "b": j, "cmp": "earlier", "left": REF, "right": REF}
REF is {"lit": <id or value>} or {"step": i} (the output of step i, which must hold exactly one item).
Every step output is a list of ids/values.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ixmem.world.compose import Composition

Step = dict[str, Any]
MEMORY_OPS = ("fwd", "bwd")


def Fwd(subject: Any, relation: str) -> Step:  # noqa: N802
    return {"op": "fwd", "subject": subject, "relation": relation}


def Bwd(relation: str, value: Any) -> Step:  # noqa: N802
    return {"op": "bwd", "relation": relation, "value": value}


def Intersect(a: int, b: int) -> Step:  # noqa: N802
    return {"op": "intersect", "a": a, "b": b}


def Minus(a: int, entity: Any) -> Step:  # noqa: N802
    return {"op": "minus", "a": a, "entity": entity}


def Compare(a: int, b: int, cmp: str, left: Any, right: Any) -> Step:  # noqa: N802
    return {"op": "compare", "a": a, "b": b, "cmp": cmp, "left": left, "right": right}


def lit(x: str) -> dict[str, str]:
    return {"lit": x}


def ref(i: int) -> dict[str, int]:
    return {"step": i}


def plan_for(comp: Composition, anchors: tuple[str, ...] | None = None) -> list[Step]:
    """Gold plan for a composition. `anchors` gives the question's order for compare."""
    anchors = anchors or comp.anchors
    k = comp.kind
    if k == "fwd1":
        return [Fwd(lit(anchors[0]), comp.relations[0])]
    if k == "bwd1":
        return [Bwd(comp.relations[0], lit(anchors[0]))]
    if k in ("chain2", "chain3"):
        steps = [Fwd(lit(anchors[0]), comp.relations[0])]
        for i, r in enumerate(comp.relations[1:]):
            steps.append(Fwd(ref(i), r))
        return steps
    if k == "intersect":
        (r1, r2), (a, b) = comp.relations, anchors
        return [Bwd(r1, lit(a)), Bwd(r2, lit(b)), Intersect(0, 1)]
    if k == "shared":
        r, s = comp.relations[0], anchors[0]
        return [Fwd(lit(s), r), Bwd(r, ref(0)), Minus(1, lit(s))]
    if k == "compare":
        r, (a, b) = comp.relations[0], anchors
        return [Fwd(lit(a), r), Fwd(lit(b), r), Compare(0, 1, "earlier", lit(a), lit(b))]
    raise ValueError(f"no plan for kind {k}")


def n_memory_calls(plan: list[Step]) -> int:
    return sum(1 for s in plan if s["op"] in MEMORY_OPS)


def resolve(r: dict[str, Any], outputs: list[list[str]]) -> str | None:
    """Resolve a REF to a single id/value; None if the referenced step did not yield exactly one item."""
    if "lit" in r:
        return r["lit"]
    out = outputs[r["step"]]
    return out[0] if len(out) == 1 else None


def apply_set_op(step: Step, outputs: list[list[str]]) -> list[str]:
    """Execute a non-memory step on earlier outputs (pure Python)."""
    op = step["op"]
    if op == "intersect":
        b = set(outputs[step["b"]])
        return sorted(x for x in set(outputs[step["a"]]) if x in b)
    if op == "minus":
        e = resolve(step["entity"], outputs)
        return sorted(x for x in set(outputs[step["a"]]) if x != e)
    if op == "compare":
        left, right = resolve(step["left"], outputs), resolve(step["right"], outputs)
        ya, yb = resolve(ref(step["a"]), outputs), resolve(ref(step["b"]), outputs)
        try:
            ia, ib = int(ya), int(yb)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return []
        if step["cmp"] != "earlier":
            raise ValueError(step["cmp"])
        if ia == ib or left is None or right is None:
            return []
        return [left] if ia < ib else [right]
    raise ValueError(f"not a set op: {op}")


def execute(plan: list[Step], memory_step: Callable[[str, str, str], list[str]]) -> list[list[str]]:
    """Run a plan; memory_step(op, relation, arg) answers fwd/bwd. Returns every step's output.

    A memory step whose argument cannot be resolved yields [] without calling memory.
    """
    outputs: list[list[str]] = []
    for step in plan:
        if step["op"] == "fwd":
            arg = resolve(step["subject"], outputs)
            outputs.append(memory_step("fwd", step["relation"], arg) if arg is not None else [])
        elif step["op"] == "bwd":
            arg = resolve(step["value"], outputs)
            outputs.append(memory_step("bwd", step["relation"], arg) if arg is not None else [])
        else:
            outputs.append(apply_set_op(step, outputs))
    return outputs
