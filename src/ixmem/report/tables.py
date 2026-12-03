"""Markdown tables built only from run metrics (results/runs/*/metrics.json)."""

from __future__ import annotations

from statistics import mean

from ixmem.config import CONDITIONS as COND_ORDER
from ixmem.config import QUESTION_TYPES
from ixmem.report.collect import acc_over_seeds, conditions_present, seed_stats
from ixmem.world.stats import bin_labels


def _fmt(vals: list[float]) -> str:
    if not vals:
        return "–"
    m, lo, hi = seed_stats(vals)
    return f"{100 * m:.1f}" if len(vals) == 1 else f"{100 * m:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"


def _md(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join([" --- "] * len(header)) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def accuracy_table(runs: list[dict], reasoner: str, T: int, types: list[str] | None = None) -> str:
    types = types or [t for t in QUESTION_TYPES if any(t in m["accuracy"] for m in runs)]
    rows = [
        [c] + [_fmt(acc_over_seeds(runs, c, t, reasoner, T)) for t in types] for c in conditions_present(runs)
    ]
    n_seeds = len({m["seed"] for m in runs})
    note = f"\nAccuracy (%) with the {reasoner} reasoner, max_turns = {T}; mean over {n_seeds} seed(s)"
    note += ", [min, max] over seeds.\n" if n_seeds > 1 else ".\n"
    return _md(["condition"] + types, rows) + note


def budget_table(runs: list[dict]) -> str:
    rows = []
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c]
        b = ms[0]["budget"]
        cov = mean(m["coverage"]["joinable"] for m in ms)
        rows.append([c, str(b["tokens"]), f"{b['ratio_to_B1']:.3f}", str(b["cards"]), str(b["generator_calls"]),
                     f"{100 * cov:.1f}"])  # fmt: skip
    note = "\nTraining tokens per epoch (memory tokenizer), ratio to B1 (= F+B), cards, generator calls, and "
    note += (
        "coverage (% of join-able test questions whose composition is in the join set; mean over seeds).\n"
    )
    return _md(["condition", "tokens", "ratio to B1", "cards", "generator calls", "coverage %"], rows) + note


def probe_table(runs: list[dict], bins: list[int] | None = None, side: str = "B") -> str:
    """p_f (A and B) and p_i (exact-set) by list length with template set `side`."""
    labels = bin_labels(bins or [1, 2, 4, 8, 16])
    rows = []
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c]
        pf = mean(m["probes"]["B"]["forward"]["overall"] for m in ms)
        pfa = mean(m["probes"]["A"]["forward"]["overall"] for m in ms)
        cells = []
        for b in labels:
            bb = [m["probes"][side]["backward"]["by_bin"] for m in ms]
            vals = [x[b]["exact"] for x in bb if b in x]
            cells.append(f"{100 * mean(vals):.1f}" if vals else "–")
        rows.append([c, f"{100 * pfa:.1f}", f"{100 * pf:.1f}"] + cells)
    phr = "query phrasing B" if side == "B" else "training phrasing A"
    note = f"\np_f with train phrasing (A) and query phrasing (B); p_i (exact-set, {phr}) by list length."
    note += " Mean over seeds.\n"
    return _md(["condition", "p_f (A)", "p_f (B)"] + [f"p_i {b}" for b in labels], rows) + note


def error_model_table(runs: list[dict]) -> str:
    types = [t for t in QUESTION_TYPES if any(t in m.get("error_model", {}).get("by_type", {}) for m in runs)]
    rows = []
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c and m.get("error_model")]
        cells = []
        for t in types:
            pr = [m["error_model"]["by_type"][t]["predicted"] for m in ms if t in m["error_model"]["by_type"]]
            ob = [m["error_model"]["by_type"][t]["observed"] for m in ms if t in m["error_model"]["by_type"]]
            cells.append(f"{100 * mean(pr):.1f} / {100 * mean(ob):.1f}" if pr else "–")
        mae = mean(m["error_model"]["mean_abs_error"] for m in ms) if ms else None
        rows.append([c] + cells + [f"{100 * mae:.1f}" if mae is not None else "–"])
    note = "\nPredicted / observed oracle accuracy (%) at max_turns = 4, and mean absolute error (points). Mean over seeds.\n"
    return _md(["condition"] + types + ["MAE"], rows) + note


def attribution_table(runs: list[dict], T: int = 4) -> str:
    labels = ["fwd_wrong", "bwd_missing", "bwd_extra", "set_op", "over_budget"]
    rows = []
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c and str(T) in m["failure_attribution"]]
        tot = sum(m["failure_attribution"][str(T)]["total_wrong"] for m in ms)
        counts = [sum(m["failure_attribution"][str(T)]["labels"][lab] for m in ms) for lab in labels]
        rows.append([c, str(tot)] + [str(x) for x in counts])
    note = f"\nOracle-reasoner wrong answers at max_turns = {T}, by first wrong step (summed over seeds).\n"
    return _md(["condition", "wrong"] + labels, rows) + note


def filter_table(runs: list[dict], filter_turns: int = 1000) -> str:
    """Gold-plan oracle (T = 4) vs database-style filter plans: accuracy and mean memory calls."""
    rows = []
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c and "oracle_filter" in m.get("mean_memory_calls", {})]
        if not ms:
            continue
        for t in ("intersect", "shared"):
            o = acc_over_seeds(ms, c, t, "oracle", 4)
            f = acc_over_seeds(ms, c, t, "oracle_filter", filter_turns)
            oc = mean(m["mean_memory_calls"]["oracle"].get(t, 0) for m in ms)
            fc = mean(m["mean_memory_calls"]["oracle_filter"].get(t, 0) for m in ms)
            rows.append([c, t, _fmt(o), _fmt(f), f"{oc:.1f}", f"{fc:.1f}"])
    if not rows:
        return ""
    note = "\nAccuracy (%) of the gold plan (oracle, T = 4) and of the filter plan (shorter list + forward checks, no"
    note += " turn limit), with mean memory calls per question. Mean over seeds, [min, max].\n"
    return (
        _md(
            ["condition", "type", "oracle (gold plan)", "filter plan", "calls (gold)", "calls (filter)"], rows
        )
        + note
    )


def error_model_v2_table(runs: list[dict]) -> str:
    ms_all = [m for m in runs if m.get("error_model_v2")]
    if not ms_all:
        return ""
    types = [t for t in QUESTION_TYPES if any(t in m["error_model_v2"]["by_type"] for m in ms_all)]
    rows = []
    for c in conditions_present(ms_all):
        ms = [m for m in ms_all if m["condition"] == c]
        cells = []
        for t in types:
            pr = [
                m["error_model_v2"]["by_type"][t]["predicted"]
                for m in ms
                if t in m["error_model_v2"]["by_type"]
            ]
            ob = [
                m["error_model_v2"]["by_type"][t]["observed"]
                for m in ms
                if t in m["error_model_v2"]["by_type"]
            ]
            cells.append(f"{100 * mean(pr):.1f} / {100 * mean(ob):.1f}" if pr else "–")
        v1a = mean(m["error_model"]["mean_abs_error"] for m in ms)
        v1m = mean(m["error_model"]["mean_abs_error_multistep"] for m in ms)
        v2a = mean(m["error_model_v2"]["mean_abs_error"] for m in ms)
        v2m = mean(m["error_model_v2"]["mean_abs_error_multistep"] for m in ms)
        rows.append(
            [c] + cells + [f"{100 * v1a:.1f}", f"{100 * v1m:.1f}", f"{100 * v2a:.1f}", f"{100 * v2m:.1f}"]
        )
    note = "\nError model v2 (calibrated on dev traces): predicted / observed test oracle accuracy (%), T = 4. MAE in"
    note += " points for v1 (test-side probes) and v2, over all types and over multi-step types only. Mean over seeds.\n"
    return _md(["condition"] + types + ["v1 MAE", "v1 MAE multi", "v2 MAE", "v2 MAE multi"], rows) + note


def timing_table(runs: list[dict]) -> str:
    rows = []
    for m in sorted(runs, key=lambda m: (m["seed"], list(COND_ORDER).index(m["condition"]))):
        tr = m["train"]
        per_epoch = tr["train_time_s"] / max(1, tr["epochs"])
        rows.append([m["condition"], str(m["seed"]), str(tr["epochs"]), tr["stop_reason"],
                     f"{tr['train_time_s'] / 60:.1f}", f"{per_epoch / 60:.1f}", f"{m['eval']['time_s'] / 60:.1f}",
                     f"{tr['peak_vram_gb']:.2f}" if tr.get("peak_vram_gb") else "–"])  # fmt: skip
    note = "\nPer run: epochs trained, stop reason, training minutes, minutes per epoch (incl. probe), eval minutes, "
    note += "peak training VRAM (GB). Measured on the laptop GPU.\n"
    header = ["condition", "seed", "epochs", "stop", "train min", "min/epoch", "eval min", "VRAM GB"]
    return _md(header, rows) + note
