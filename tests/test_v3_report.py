"""v3 report arithmetic on synthetic metrics: best reasoner, crossover m*, H5/H6/H9 checks, figures."""

from __future__ import annotations

from ixmem.report import v3
from ixmem.report.v3_figs import make_v3_report

BINS = {b: {"exact": 0.5, "n": 10} for b in ("1", "2-3", "4-7", "8-15", "16+")}


def run(exp, cond, m, seed, inter, shared, chain=0.9, direct=0.0):
    acc = {}
    for t, v in (("intersect", inter), ("shared", shared), ("chain2", chain), ("chain3", chain)):
        acc[t] = {
            "oracle": {"4": {"acc": v}},
            "direct": {"4": {"acc": direct}},
            "oracle_filter": {"1000": {"acc": v - 0.01}},
        }
    return {
        "exp": exp,
        "condition": cond,
        "seed": seed,
        "world": "tiny",
        "accuracy": acc,
        "budget": {"tokens": 1000, "join_budget_multiplier": m},
        "train": {"epochs": 6},
        "coverage": {"joinable": 0.5},
        "probes": {s: {"backward": {"by_bin": BINS}} for s in "AB"},
    }


def synthetic():
    return [
        run("killtest2", "F+B", None, 0, 0.50, 0.55),
        run("killtest2", "F+B", None, 1, 0.46, 0.53),
        run("killtest2", "F+J", None, 0, 0.0, 0.0, direct=0.20),
        run("killtest2", "F+J", None, 1, 0.0, 0.0, direct=0.18),
        run("v3_m2", "F+J", 2.0, 0, 0.30, 0.30),
        run("v3_m4", "F+J", 4.0, 0, 0.47, 0.52),
        run("v3_m2", "F+B+J", 2.0, 0, 0.60, 0.60),
        run("v3_eqF", "F", None, 0, 0.0, 0.0, chain=0.95),
        run("v3_eqF", "F", None, 1, 0.0, 0.0, chain=0.94),
    ]


def test_best_picks_direct_when_higher():
    pts = v3.points(synthetic())
    b = v3.best(pts[("tiny", "F+J", 1.0)], "intersect")
    assert b["reasoner"] == "direct" and abs(b["mean"] - 0.19) < 1e-9 and b["n"] == 2


def test_crossover_and_checks(tmp_path):
    runs = synthetic()
    pts = v3.points(runs)
    assert v3.crossover_m(pts, "tiny") == (4.0, 4.0)  # F+B mean 0.51; m=4 mean 0.495 is within 3 points
    checks = {c["id"]: c["met"] for c in v3.check_v3(pts)}
    assert checks["H5"] is False  # m<=2 F+J far below F+B
    assert checks["H6"] is False  # F+B+J above F+J at m=2
    assert checks["H9"] is False  # F(6 ep) chain 94.5 vs F+B 90: within 5 points
    assert checks["H8"] is None and checks["H10"] is None
    written = make_v3_report(runs, tmp_path)
    names = {p.name for p in written}
    assert {"crossover_tiny.png", "phrasing.png", "crossover_tiny.md", "hypotheses_v3.md"} <= names


def test_join_split_skips_runs_without_files():
    from ixmem.report.join_diag import join_split_table

    assert join_split_table(synthetic()) == ""
