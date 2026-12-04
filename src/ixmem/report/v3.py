"""v3 analyses across experiments (SPEC_v3_TMLR.md §7): crossover vs. budget multiplier, compute-matched view,
equal-epoch control and the mechanical checks of H5–H10 (docs/hypotheses_v3.md).

A "point" is (world, condition, m): all runs with that world, condition and join budget multiplier, pooled over
experiments (the kill test v2 runs are m = 1; the v3_eqF runs are kept apart as condition "F (6 ep)").
"""

from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any

SET_TYPES = ("intersect", "shared")
REASONERS = (("oracle", "4"), ("oracle_filter", "1000"), ("direct", "4"))
R_LABEL = {"oracle": "gold plan", "oracle_filter": "filter plan", "direct": "direct"}
V3_EXPS = ("killtest2", "v3_")  # killtest2 + every exp whose name starts with v3_
CURVE_CONDS = ("F+B", "F+J", "F+J_oracle", "F+B+J")
NEAR = 0.03  # "within 3 points" (H5, H7)
DEFAULT_MARGIN = 0.05  # margin when a cell has a single seed (H6, H10)


def v3_runs(runs: list[dict]) -> list[dict]:
    return [m for m in runs if m["exp"] == "killtest2" or m["exp"].startswith("v3_")]


def multiplier(m: dict) -> float:
    return float(m["budget"].get("join_budget_multiplier") or 1.0)


def cond_key(m: dict) -> str:
    return "F (6 ep)" if m["exp"] == "v3_eqF" else m["condition"]


def points(runs: list[dict]) -> dict[tuple[str, str, float], list[dict]]:
    out: dict[tuple[str, str, float], list[dict]] = defaultdict(list)
    for m in v3_runs(runs):
        out[(m["world"], cond_key(m), multiplier(m))].append(m)
    return dict(out)


def acc_values(ms: list[dict], qtype: str, reasoner: str, T: str) -> list[float]:
    return [m["accuracy"][qtype][reasoner][T]["acc"] for m in ms
            if qtype in m["accuracy"] and T in m["accuracy"][qtype].get(reasoner, {})]  # fmt: skip


def best(ms: list[dict], qtype: str) -> dict[str, Any] | None:
    """Best reasoner on the seed mean: {reasoner, mean, min, max, n}."""
    cands = []
    for r, T in REASONERS:
        v = acc_values(ms, qtype, r, T)
        if v:
            cands.append({"reasoner": r, "mean": mean(v), "min": min(v), "max": max(v), "n": len(v)})
    return max(cands, key=lambda c: c["mean"]) if cands else None


def margin(a: dict, b: dict) -> float:
    if a["n"] < 2 or b["n"] < 2:
        return DEFAULT_MARGIN
    return max(a["max"] - a["min"], b["max"] - b["min"])


def compute(ms: list[dict]) -> dict[str, float]:
    tok = mean(m["budget"]["tokens"] for m in ms)
    ep = mean(m["train"]["epochs"] for m in ms)
    return {"tokens": tok, "epochs": ep, "total_tokens": mean(m["budget"]["tokens"] * m["train"]["epochs"] for m in ms),
            "coverage": mean(m["coverage"]["joinable"] for m in ms)}  # fmt: skip


def crossover_table(pts: dict, world: str = "tiny") -> str:
    rows = []
    for (w, c, mm), ms in sorted(pts.items(), key=lambda kv: (kv[0][1], kv[0][2])):
        if w != world or c not in CURVE_CONDS:
            continue
        cells = []
        for t in SET_TYPES:
            b = best(ms, t)
            rng = f" [{100 * b['min']:.1f}, {100 * b['max']:.1f}]" if b["n"] > 1 else ""
            cells.append(f"{100 * b['mean']:.1f}{rng} ({R_LABEL[b['reasoner']]})")
        cp = compute(ms)
        rows.append(f"| {c} | {mm:g} | {len(ms)} | " + " | ".join(cells) +
                    f" | {100 * cp['coverage']:.1f} | {cp['tokens'] / 1e3:.0f}k | {cp['epochs']:.1f} | "
                    f"{cp['total_tokens'] / 1e6:.2f}M |")  # fmt: skip
    if not rows:
        return ""
    head = ("| condition | m | seeds | intersect | shared | join coverage | tokens/epoch | epochs | total tokens |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |")  # fmt: skip
    note = (f"\n\n{world} world. Accuracy (%) of the best reasoner per cell (in brackets: seed range, and which "
            "reasoner), mean over seeds. Join coverage: share (%) of join-able test questions whose composition is "
            "in the join set. Tokens/epoch is the matched budget; total tokens = tokens/epoch x epochs "
            "(the compute actually spent).")  # fmt: skip
    return head + "\n" + "\n".join(rows) + note + "\n"


def crossover_m(pts: dict, world: str) -> tuple[float | None, float | None]:
    """(m*, largest tested m): smallest tested m where F+J is within 3 points of F+B (m = 1), set-type mean."""
    fb = pts.get((world, "F+B", 1.0))
    if not fb:
        return None, None
    target = mean(best(fb, t)["mean"] for t in SET_TYPES)
    ms = sorted(mm for (w, c, mm) in pts if w == world and c == "F+J")
    for mm in ms:
        if mean(best(pts[(world, "F+J", mm)], t)["mean"] for t in SET_TYPES) >= target - NEAR:
            return mm, max(ms)
    return None, (max(ms) if ms else None)


def check_v3(pts: dict, cost_rows: list[dict] | None = None) -> list[dict[str, Any]]:
    out = []
    w = "tiny"
    fb = pts.get((w, "F+B", 1.0))
    # H5: F+J at m <= 2 within 3 points of F+B on intersect or shared
    q, met, ok = [], False, bool(fb)
    for t in SET_TYPES:
        if not fb:
            break
        ref = best(fb, t)["mean"]
        for mm in (1.0, 2.0):
            ms = pts.get((w, "F+J", mm))
            if ms:
                v = best(ms, t)["mean"]
                q.append(f"{t}: F+J m={mm:g} {100 * v:.1f} vs F+B {100 * ref:.1f}")
                met |= v >= ref - NEAR
            else:
                ok = False
    out.append({"id": "H5", "quantities": "; ".join(q), "met": met if ok else ("yes" if met else None)})
    # H6: at any tested m >= 2, F+J beats F+B+J by more than the margin
    q, met, tested = [], False, False
    for (ww, c, mm), ms in sorted(pts.items()):
        if ww != w or c != "F+B+J" or mm < 2 or (w, "F+J", mm) not in pts:
            continue
        tested = True
        for t in SET_TYPES:
            a, b = best(pts[(w, "F+J", mm)], t), best(ms, t)
            q.append(f"{t} m={mm:g}: F+J {100 * a['mean']:.1f} vs F+B+J {100 * b['mean']:.1f}")
            met |= a["mean"] - b["mean"] > margin(a, b)
    out.append({"id": "H6", "quantities": "; ".join(q), "met": met if tested else None})
    # H7: counting ratio (uniform 90% / dB) increases smoke -> tiny -> small; trained m* where available
    q, met = [], None
    if cost_rows:
        order = {"smoke": 0, "tiny": 1, "small": 2}
        rows = sorted((r for r in cost_rows if r["world"] in order), key=lambda r: order[r["world"]])
        ratios = [float(r["m_uniform_90"]) for r in rows]
        q.append(
            "counting m(90%): "
            + ", ".join(f"{r['world']} {x:.2f}" for r, x in zip(rows, ratios, strict=True))
        )
        if len(rows) >= 2:
            met = any(b <= a for a, b in zip(ratios, ratios[1:], strict=False))
        trained = {}
        for r in rows:
            mstar, mmax = crossover_m(pts, r["world"])
            if mmax is not None:
                trained[r["world"]] = mstar
                q.append(f"trained m* {r['world']}: " + (f"{mstar:g}" if mstar else f"> {mmax:g}"))
        if len(rows) < 3:
            q.append("small world not analysed: not testable in full")
            met = met if met else None
        defined = [(order[k], v) for k, v in trained.items() if v is not None]
        if len(defined) >= 2:
            defined.sort()
            met = bool(met) or any(b < a for (_, a), (_, b) in zip(defined, defined[1:], strict=False))
    out.append({"id": "H7", "quantities": "; ".join(q), "met": met})
    out.append({"id": "H8", "quantities": "F+B_rich not built (decisions.md, entry 23)", "met": None})
    # H9: equal-epoch F vs F+B (m = 1), chain2 and chain3, oracle T4
    q, met = [], None
    fe = pts.get((w, "F (6 ep)", 1.0))
    if fe and fb:
        met = False
        for t in ("chain2", "chain3"):
            a, b = mean(acc_values(fe, t, "oracle", "4")), mean(acc_values(fb, t, "oracle", "4"))
            q.append(f"{t}: F(6 ep) {100 * a:.1f} vs F+B {100 * b:.1f}")
            met |= abs(a - b) > 0.05
    out.append({"id": "H9", "quantities": "; ".join(q), "met": met})
    out.append({"id": "H10", "quantities": "Phase C (real data) not run", "met": None})
    return out


def hypotheses_v3_table(checks: list[dict]) -> str:
    lab = {True: "yes", False: "no", None: "not testable yet", "yes": "yes (partial data)"}
    rows = [f"| {c['id']} | {c['quantities'] or '-'} | {lab[c['met']]} |" for c in checks]
    return ("| hypothesis | quantities (from run metrics) | counter-criterion met? |\n| --- | --- | --- |\n"
            + "\n".join(rows) + "\n\nCounter-criteria as pre-registered in docs/hypotheses_v3.md (frozen before the "
            "v3 runs); 'no' means the result that would count against the hypothesis did not occur. Best reasoner "
            "per cell, mean over seeds, %.\n")  # fmt: skip
