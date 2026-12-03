"""Error model v2: calibrated on DEV oracle traces, predicts TEST oracle accuracy (no test information used).

Calibration (dev split, T = 4): every memory step whose input was correct contributes
  forward:  p_f[relation]                     = P(output == gold)
  backward: recall[relation, bin]             = mean per-name recall |P∩G|/|G|
            extra[relation, bin]              = P(output contains a non-gold name)
            exact[relation, bin]              = P(output == gold)
  intersect answers: e_int = P(final answer has a non-gold name | all gold names present)
Prediction for a test question (gold list lengths from the fact table):
  fwd1 / chain:  prod p_f            compare: p + (1 - p) / 2 with p = p_f(a) p_f(b) (a wrong year still picks
  the right person half the time)    bwd1: exact[r, bin]
  intersect:     (recall_1 * recall_2)^|answer| * (1 - e_int)
  shared:        p_f(r) * recall[r, bin]^(|list| - 1) * (1 - extra[r, bin])
Sparse cells fall back to the bin pooled over relations, then to the overall rate (MIN_N steps needed).
"""

from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any

from ixmem.questions.plans import MEMORY_OPS, resolve
from ixmem.world.stats import bin_label

MULTISTEP = ("chain2", "chain3", "intersect", "shared", "compare")
MIN_N = 3


def calibrate(
    dev_qs: list[dict], dev_traces: list[dict], dev_gold: list[list[list[str]]], bins: list[int]
) -> dict:
    fwd: dict[str, list[bool]] = defaultdict(list)
    bwd: dict[tuple[str, str], list[tuple[float, bool, bool]]] = defaultdict(list)
    e_int: list[bool] = []
    for q, t, gold in zip(dev_qs, dev_traces, dev_gold, strict=True):
        if t.get("over_budget") or "step_outputs" not in t:
            continue
        outs = t["step_outputs"]
        for k, step in enumerate(q["plan"]):
            if step["op"] not in MEMORY_OPS or k >= len(outs):
                continue
            key = "subject" if step["op"] == "fwd" else "value"
            if resolve(step[key], outs) != resolve(step[key], gold):  # input wrong: not this step's fault
                continue
            p, g = set(outs[k]), set(gold[k])
            if step["op"] == "fwd":
                fwd[step["relation"]].append(p == g)
            elif g:
                b = bin_label(len(g), bins)
                bwd[(step["relation"], b)].append((len(p & g) / len(g), bool(p - g), p == g))
        if q["type"] == "intersect" and outs:
            ans, g = set(t["answer"]), set(q["answer"])
            if g <= ans:
                e_int.append(bool(ans - g))
    return {"fwd": dict(fwd), "bwd": dict(bwd), "e_int": e_int}


def _bwd_stat(cal: dict, rel: str, b: str, idx: int) -> float:
    cell = cal["bwd"].get((rel, b), [])
    if len(cell) >= MIN_N:
        return mean(x[idx] for x in cell)
    pooled = [x for (r, bb), v in cal["bwd"].items() if bb == b for x in v]
    if len(pooled) >= MIN_N:
        return mean(x[idx] for x in pooled)
    allv = [x for v in cal["bwd"].values() for x in v]
    return mean(x[idx] for x in allv) if allv else 0.0


def _pf(cal: dict, rel: str, fallback: dict) -> float:
    cell = cal["fwd"].get(rel, [])
    if len(cell) >= MIN_N:
        return mean(cell)
    fb = fallback["forward"]["by_relation"].get(rel)
    return fb["acc"] if fb else fallback["forward"]["overall"]


def predict(q: dict, gold: list[list[str]], cal: dict, probes_b: dict, bins: list[int]) -> float:
    t, plan = q["type"], q["plan"]
    pf = [(_pf(cal, s["relation"], probes_b)) for s in plan if s["op"] == "fwd"]
    if t == "compare":
        p = pf[0] * pf[1]
        return p + (1 - p) / 2
    if t in ("fwd1", "chain2", "chain3"):
        out = 1.0
        for x in pf:
            out *= x
        return out
    if t == "bwd1":
        return _bwd_stat(cal, plan[0]["relation"], bin_label(max(1, len(gold[0])), bins), 2)
    if t == "intersect":
        r1 = _bwd_stat(cal, plan[0]["relation"], bin_label(max(1, len(gold[0])), bins), 0)
        r2 = _bwd_stat(cal, plan[1]["relation"], bin_label(max(1, len(gold[1])), bins), 0)
        e = mean(cal["e_int"]) if len(cal["e_int"]) >= MIN_N else 0.0
        return (r1 * r2) ** len(q["answer"]) * (1 - e)
    if t == "shared":
        rel, n = plan[1]["relation"], len(gold[1])
        b = bin_label(max(1, n), bins)
        rec, extra = _bwd_stat(cal, rel, b, 0), _bwd_stat(cal, rel, b, 1)
        return pf[0] * rec ** max(0, n - 1) * (1 - extra)
    raise ValueError(t)


def error_model_v2(
    dev: tuple[list[dict], list[dict], list[list[list[str]]]],
    test_qs: list[dict], test_gold: list[list[list[str]]], test_correct: list[bool],
    probes_b: dict, bins: list[int],
) -> dict[str, Any]:  # fmt: skip
    cal = calibrate(*dev, bins)
    pred_by: dict[str, list[float]] = defaultdict(list)
    obs_by: dict[str, list[bool]] = defaultdict(list)
    for q, g, ok in zip(test_qs, test_gold, test_correct, strict=True):
        pred_by[q["type"]].append(predict(q, g, cal, probes_b, bins))
        obs_by[q["type"]].append(ok)
    table = {}
    for t in sorted(pred_by):
        pr, ob = mean(pred_by[t]), mean(obs_by[t])
        table[t] = {"predicted": pr, "observed": ob, "abs_error": abs(pr - ob), "n": len(obs_by[t])}
    errs = [v["abs_error"] for v in table.values()]
    multi = [v["abs_error"] for t, v in table.items() if t in MULTISTEP]
    return {
        "by_type": table,
        "mean_abs_error": mean(errs) if errs else None,
        "mean_abs_error_multistep": mean(multi) if multi else None,
        "calibration_n": {"fwd_steps": sum(len(v) for v in cal["fwd"].values()),
                          "bwd_steps": sum(len(v) for v in cal["bwd"].values()),
                          "intersect": len(cal["e_int"])},
    }  # fmt: skip


def multistep_mae(table: dict[str, dict]) -> float | None:
    vals = [v["abs_error"] for t, v in table.items() if t in MULTISTEP]
    return mean(vals) if vals else None
