"""`ixmem report`: results/summary.csv, per-experiment figures and tables, all from run folders.

Colors: one fixed hue per condition (the dataviz skill's reference categorical slots 1-5, in order), so a
condition keeps its color in every figure regardless of which conditions are present.
"""

from __future__ import annotations

from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ixmem.report import diagnostics, tables  # noqa: E402
from ixmem.report.analysis import coverage_split, coverage_split_table  # noqa: E402
from ixmem.report.collect import (  # noqa: E402
    SUMMARY_FIELDS,
    acc_over_seeds,
    by_exp,
    conditions_present,
    load_runs,
    seed_stats,
    summary_rows,
    write_csv,
)
from ixmem.report.hypotheses import check_hypotheses, hypotheses_table  # noqa: E402
from ixmem.world.stats import bin_labels  # noqa: E402

COND_COLORS = {
    "F": "#2a78d6",
    "F+B": "#eb6834",
    "F+J": "#1baf7a",
    "F+B+J": "#eda100",
    "F+J_oracle": "#e87ba4",
}
INK, MUTED, GRID = "#222222", "#6b6b6b", "#e6e6e6"
KILLTEST_TYPES = ["chain2", "intersect", "shared"]


def _style(ax, title: str, ylabel: str) -> None:
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def _seed_note(runs: list[dict]) -> str:
    n = len({m["seed"] for m in runs})
    return f"{n} seed{'s' if n != 1 else ''}" + (
        "; bars = mean, whiskers = min–max over seeds" if n > 1 else ""
    )


def fig_killtest(runs: list[dict], out: Path, reasoner: str = "oracle", T: int = 4) -> Path:
    conds = conditions_present(runs)
    types = [t for t in KILLTEST_TYPES if any(t in m["accuracy"] for m in runs)]
    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=150)
    width = 0.8 / max(1, len(conds))
    for i, c in enumerate(conds):
        xs, ys, lo, hi = [], [], [], []
        for j, t in enumerate(types):
            vals = acc_over_seeds(runs, c, t, reasoner, T)
            if not vals:
                continue
            m, a, b = seed_stats(vals)
            xs.append(j - 0.4 + width * (i + 0.5))
            ys.append(100 * m)
            lo.append(100 * (m - a))
            hi.append(100 * (b - m))
        ax.bar(xs, ys, width=width * 0.9, color=COND_COLORS[c], label=c, edgecolor="white", linewidth=1)
        for x, y, h in zip(xs, ys, hi, strict=True):  # value labels: a 0% bar must read as 0, not missing
            ax.text(x, y + h + 1.5, f"{y:.0f}", ha="center", va="bottom", fontsize=6.5, color=MUTED)
        if len({m["seed"] for m in runs}) > 1:
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=INK, elinewidth=1, capsize=2)
    ax.set_xticks(range(len(types)), types)
    ax.set_ylim(0, 100)
    _style(ax, f"Accuracy by condition — {reasoner} reasoner, max_turns = {T}", "test accuracy (%)")
    ax.legend(frameon=False, fontsize=8, ncol=len(conds), loc="upper center", bbox_to_anchor=(0.5, -0.1))
    fig.text(0.99, 0.01, _seed_note(runs), ha="right", fontsize=7, color=MUTED)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_turns(runs: list[dict], out: Path, qtype: str = "intersect") -> Path:
    fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=150)
    turns = sorted({int(T) for m in runs for T in m["accuracy"].get(qtype, {}).get("oracle", {})})
    for c in conditions_present(runs):
        ys = [
            100 * mean(v) if (v := acc_over_seeds(runs, c, qtype, "oracle", T)) else float("nan")
            for T in turns
        ]
        ax.plot(turns, ys, color=COND_COLORS[c], linewidth=2, marker="o", markersize=6, label=c)
    ax.set_xticks(turns)
    ax.set_xlabel("max_turns (memory calls allowed)", color=MUTED, fontsize=9)
    ax.set_ylim(0, 100)
    _style(ax, f"{qtype}: accuracy vs turn budget (oracle reasoner)", "test accuracy (%)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_probe_listlen(runs: list[dict], out: Path) -> Path:
    labels = bin_labels()
    fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=150)
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c]
        ys = []
        for b in labels:
            vals = [
                m["probes"]["B"]["backward"]["by_bin"][b]["exact"]
                for m in ms
                if b in m["probes"]["B"]["backward"]["by_bin"]
            ]
            ys.append(100 * mean(vals) if vals else float("nan"))
        ax.plot(range(len(labels)), ys, color=COND_COLORS[c], linewidth=2, marker="o", markersize=6, label=c)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_xlabel("backward list length (subjects)", color=MUTED, fontsize=9)
    ax.set_ylim(0, 100)
    _style(ax, "Backward probe p_i (exact-set, query phrasing) vs list length", "p_i (%)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_error_model(runs: list[dict], out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(4.8, 4.6), dpi=150)
    ax.plot([0, 100], [0, 100], color=MUTED, linewidth=1, linestyle="--", zorder=1)
    for c in conditions_present(runs):
        ms = [m for m in runs if m["condition"] == c and m.get("error_model")]
        types = sorted({t for m in ms for t in m["error_model"]["by_type"]})
        for t in types:
            pr = mean(
                m["error_model"]["by_type"][t]["predicted"] for m in ms if t in m["error_model"]["by_type"]
            )
            ob = mean(
                m["error_model"]["by_type"][t]["observed"] for m in ms if t in m["error_model"]["by_type"]
            )
            ax.scatter(100 * pr, 100 * ob, s=40, color=COND_COLORS[c], edgecolor="white", linewidth=1.5, zorder=3,
                       label=c if t == types[0] else None)  # fmt: skip
            if (
                100 * max(pr, ob) > 2 and 100 * min(pr, ob) < 80
            ):  # label only points outside the dense corners
                ax.annotate(
                    t,
                    (100 * pr, 100 * ob),
                    xytext=(4, 3),
                    textcoords="offset points",
                    fontsize=6,
                    color=MUTED,
                )
    ax.text(98, 2, "unlabelled points: see table error_model", ha="right", fontsize=6, color=MUTED)
    ax.set_xlim(-2, 102)
    ax.set_ylim(-2, 102)
    ax.set_xlabel("predicted oracle accuracy (%)", color=MUTED, fontsize=9)
    _style(ax, "Error model: predicted vs observed (T = 4)", "observed oracle accuracy (%)")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def make_report(runs_dir: Path, out_dir: Path) -> list[Path]:
    runs = load_runs(runs_dir)
    written: list[Path] = []
    summary = out_dir / "summary.csv"
    write_csv(summary, summary_rows(runs), SUMMARY_FIELDS)
    written.append(summary)
    for exp, exp_runs in by_exp(runs).items():
        fdir = out_dir / "figures" / exp
        tdir = out_dir / "tables" / exp
        fdir.mkdir(parents=True, exist_ok=True)
        tdir.mkdir(parents=True, exist_ok=True)
        written += [
            fig_killtest(exp_runs, fdir / "killtest.png"),
            fig_killtest(exp_runs, fdir / "killtest_direct.png", reasoner="direct"),
            fig_turns(exp_runs, fdir / "turns.png"),
            fig_probe_listlen(exp_runs, fdir / "probe_listlen.png"),
            fig_error_model(exp_runs, fdir / "error_model.png"),
        ]
        tabs = {
            "summary": tables.accuracy_table(exp_runs, "oracle", 4),
            "summary_direct": tables.accuracy_table(exp_runs, "direct", 4),
            "killtest": tables.accuracy_table(exp_runs, "oracle", 4, KILLTEST_TYPES),
            "budget": tables.budget_table(exp_runs),
            "probes": tables.probe_table(exp_runs),
            "probes_A": tables.probe_table(exp_runs, side="A"),
            "hypotheses": hypotheses_table(check_hypotheses(exp_runs)),
            "error_model": tables.error_model_table(exp_runs),
            "attribution": tables.attribution_table(exp_runs),
        }
        tabs["timings"] = tables.timing_table(exp_runs)
        for name, md in (
            ("filter", tables.filter_table(exp_runs)),
            ("error_model_v2", tables.error_model_v2_table(exp_runs)),
            ("diag_templates", diagnostics.template_split_table(exp_runs)),
            ("diag_templates_bwd", diagnostics.template_split_table(exp_runs, "bwd")),
            ("diag_shared", diagnostics.shared_calibration_table(exp_runs)),
            ("diag_bwd_seed", diagnostics.bwd_by_seed_table(exp_runs)),
        ):
            if md:
                tabs[name] = md
        split = coverage_split(exp_runs)
        if split is not None:
            tabs["coverage_split"] = coverage_split_table(split, conditions_present(exp_runs))
        for name, md in tabs.items():
            p = tdir / f"{name}.md"
            p.write_text(md, encoding="utf-8")
            written.append(p)
    from ixmem.report.v3_figs import make_v3_report

    written += make_v3_report(runs, out_dir)
    return written
