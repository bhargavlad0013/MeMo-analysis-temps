"""Mechanical checks of the pre-registered criteria in docs/hypotheses.md, computed from run metrics.

Each check reports the quantities the criterion names and whether the *counter*-criterion ("what would count
against it") is met. Interpretation stays with the reader; this only does the arithmetic.
"""

from __future__ import annotations

from statistics import mean
from typing import Any

from ixmem.world.stats import bin_labels


def _acc(runs: list[dict], cond: str, qtype: str, reasoner: str, T: int = 4) -> list[float]:
    return [m["accuracy"][qtype][reasoner][str(T)]["acc"] for m in runs if m["condition"] == cond
            and qtype in m["accuracy"] and reasoner in m["accuracy"][qtype]]  # fmt: skip


def _best(runs: list[dict], cond: str, qtype: str) -> tuple[str, list[float]]:
    opts = {r: _acc(runs, cond, qtype, r) for r in ("oracle", "direct")}
    opts = {r: v for r, v in opts.items() if v}
    r = max(opts, key=lambda k: mean(opts[k]))
    return r, opts[r]


def _spearman(xs: list[float], ys: list[float]) -> float:
    def ranks(v: list[float]) -> list[float]:
        order = sorted(range(len(v)), key=lambda i: v[i])
        out = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out[order[k]] = (i + j) / 2
            i = j + 1
        return out

    rx, ry = ranks(xs), ranks(ys)
    mx, my = mean(rx), mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else 0.0


def check_hypotheses(runs: list[dict]) -> dict[str, Any]:
    conds = {m["condition"] for m in runs}
    out: dict[str, Any] = {}
    if {"F+B", "F+J", "F+J_oracle"} <= conds:
        rows = []
        against = False
        for t in ("intersect", "shared"):
            fb = _acc(runs, "F+B", t, "oracle")
            for jc in ("F+J_oracle", "F+J"):
                r, jv = _best(runs, jc, t)
                ok_ratio = mean(fb) >= 0.8 * mean(jv) if jc == "F+J_oracle" else None
                beats = (mean(fb) > mean(jv) and min(fb) > max(jv)) if jc == "F+J" else None
                rows.append({"type": t, "vs": jc, "vs_reasoner": r, "fb": fb, "other": jv,
                             "ratio_ok": ok_ratio, "beats_beyond_spread": beats})  # fmt: skip
                if ok_ratio is False or (jc == "F+J" and mean(fb) <= mean(jv) and max(fb) < min(jv)):
                    against = True
        out["H1"] = {"rows": rows, "counter_met": against}
    if {"F", "F+B"} <= conds:
        rows, against = [], False
        for t in ("chain2", "chain3"):
            f, fb = mean(_acc(runs, "F", t, "oracle")), mean(_acc(runs, "F+B", t, "oracle"))
            join_oracle = {
                jc: mean(_acc(runs, jc, t, "oracle")) for jc in ("F+J", "F+J_oracle") if jc in conds
            }
            join_direct = {
                jc: mean(_acc(runs, jc, t, "direct")) for jc in ("F+J", "F+J_oracle") if jc in conds
            }
            f_direct = mean(_acc(runs, "F", t, "direct"))
            gain_oracle = max((v - fb for v in join_oracle.values()), default=0.0)
            direct_gain = any(v > f_direct for v in join_direct.values())
            if abs(f - fb) > 0.05 or gain_oracle > 0.05 or not direct_gain:
                against = True
            rows.append({"type": t, "F": f, "F+B": fb, "abs_diff": abs(f - fb), "join_oracle": join_oracle,
                         "max_join_oracle_gain_over_FB": gain_oracle, "F_direct": f_direct,
                         "join_direct": join_direct})  # fmt: skip
        out["H2"] = {"rows": rows, "counter_met": against}
    if "F+B" in conds:
        labels = bin_labels()
        per_bin = []
        for b in labels:
            vals = [m["probes"]["B"]["backward"]["by_bin"][b]["exact"] for m in runs
                    if m["condition"] == "F+B" and b in m["probes"]["B"]["backward"]["by_bin"]]  # fmt: skip
            per_bin.append(mean(vals) if vals else None)
        pts = [(i, v) for i, v in enumerate(per_bin) if v is not None]
        rho = _spearman([float(i) for i, _ in pts], [v for _, v in pts])
        out["H3"] = {"bins": labels, "p_i": per_bin, "spearman": rho,
                     "counter_met": pts[-1][1] >= pts[0][1] or rho >= 0}  # fmt: skip
    cells = []
    for c in sorted(conds):
        ms = [m for m in runs if m["condition"] == c and m.get("error_model")]
        for t in ms[0]["error_model"]["by_type"] if ms else []:
            pr = mean(m["error_model"]["by_type"][t]["predicted"] for m in ms)
            ob = mean(m["error_model"]["by_type"][t]["observed"] for m in ms)
            cells.append(
                {"condition": c, "type": t, "predicted": pr, "observed": ob, "abs_error": abs(pr - ob)}
            )
    if cells:
        mae = mean(x["abs_error"] for x in cells)
        types = {x["type"] for x in cells}
        bad_types = [t for t in sorted(types) if all(x["abs_error"] > 0.10 for x in cells if x["type"] == t)]
        out["H4"] = {"cells": cells, "mae": mae, "cells_over_10": [x for x in cells if x["abs_error"] > 0.10],
                     "types_over_10_everywhere": bad_types, "counter_met": mae > 0.10 or bool(bad_types)}  # fmt: skip
    return out


def hypotheses_table(h: dict[str, Any]) -> str:
    def pc(x: float) -> str:
        return f"{100 * x:.1f}"

    lines = ["| hypothesis | quantities (from run metrics) | counter-criterion met? |", "| --- | --- | --- |"]
    if "H1" in h:
        q = "; ".join(f"{r['type']}: F+B/oracle {pc(mean(r['fb']))} vs {r['vs']}/{r['vs_reasoner']} {pc(mean(r['other']))}"
                      for r in h["H1"]["rows"])  # fmt: skip
        lines.append(f"| H1 | {q} | {'yes' if h['H1']['counter_met'] else 'no'} |")
    if "H2" in h:
        q = "; ".join(f"{r['type']}: abs(F - F+B) {pc(r['abs_diff'])}, max join gain over F+B (oracle) "
                      f"{pc(r['max_join_oracle_gain_over_FB'])}, direct F {pc(r['F_direct'])} vs joins "
                      + "/".join(pc(v) for v in r["join_direct"].values()) for r in h["H2"]["rows"])  # fmt: skip
        lines.append(f"| H2 | {q} | {'yes' if h['H2']['counter_met'] else 'no'} |")
    if "H3" in h:
        q = ", ".join(
            f"{b}: {pc(v) if v is not None else '–'}"
            for b, v in zip(h["H3"]["bins"], h["H3"]["p_i"], strict=True)
        )
        lines.append(
            f"| H3 | F+B p_i (B) {q}; Spearman {h['H3']['spearman']:.2f} | {'yes' if h['H3']['counter_met'] else 'no'} |"
        )
    if "H4" in h:
        over = (
            ", ".join(f"{x['condition']}/{x['type']} {pc(x['abs_error'])}" for x in h["H4"]["cells_over_10"])
            or "none"
        )
        q = f"MAE over {len(h['H4']['cells'])} cells {pc(h['H4']['mae'])} pts; cells > 10 pts: {over}"
        lines.append(f"| H4 | {q} | {'yes' if h['H4']['counter_met'] else 'no'} |")
    note = "\nCounter-criteria as pre-registered in docs/hypotheses.md; 'no' means the result that would count against the "
    note += "hypothesis did not occur. Accuracies in %, T = 4, mean over seeds.\n"
    return "\n".join(lines) + "\n" + note
