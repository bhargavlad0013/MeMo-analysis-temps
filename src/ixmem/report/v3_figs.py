"""v3 figures and the v3 report entry point (tables and figures in results/{tables,figures}/v3/)."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ixmem.report import v3  # noqa: E402
from ixmem.report.join_diag import join_split_table  # noqa: E402

STYLE = {"F+B": ("#1b6ca8", "-"), "F+J": ("#d1495b", "o-"), "F+J_oracle": ("#edae49", "s--"),
         "F+B+J": ("#00798c", "^-")}  # fmt: skip
BINS = ("1", "2-3", "4-7", "8-15", "16+")


def fig_crossover(pts: dict, path: Path, world: str = "tiny") -> Path | None:
    fb = pts.get((world, "F+B", 1.0))
    if not fb:
        return None
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, t in zip(axes, v3.SET_TYPES, strict=True):
        b = v3.best(fb, t)
        ax.axhline(100 * b["mean"], color=STYLE["F+B"][0], lw=1.5, label="F+B (index, m = 1)")
        ax.axhspan(100 * b["min"], 100 * b["max"], color=STYLE["F+B"][0], alpha=0.12)
        for c in ("F+J", "F+J_oracle", "F+B+J"):
            ms = sorted(mm for (w, cc, mm) in pts if w == world and cc == c)
            if not ms:
                continue
            bs = [v3.best(pts[(world, c, mm)], t) for mm in ms]
            y = [100 * x["mean"] for x in bs]
            err = [[100 * (x["mean"] - x["min"]) for x in bs], [100 * (x["max"] - x["mean"]) for x in bs]]
            ax.errorbar(ms, y, yerr=err, fmt=STYLE[c][1], color=STYLE[c][0], capsize=3, label=c)
        ax.set(xscale="log", xlabel="join budget multiplier m  (join tokens = m x index cost)", title=t)
        ax.set_xticks([1, 2, 4, 8], labels=["1", "2", "4", "8"])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlim(0.85, 9.5)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("accuracy (%), best reasoner")
    axes[1].legend(fontsize=8, loc="best")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_crossover_vs_world(pts: dict, cost_rows: list[dict], path: Path) -> Path | None:
    worlds = [r for r in cost_rows if v3.crossover_m(pts, r["world"])[1] is not None]
    if not worlds:
        return None
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    x = [int(r["facts"]) for r in cost_rows]
    ax.plot(
        x, [float(r["m_uniform_90"]) for r in cost_rows], "s--", color="grey", label="counting: uniform 90%"
    )
    for r in worlds:
        mstar, mmax = v3.crossover_m(pts, r["world"])
        if mstar is not None:
            ax.plot(int(r["facts"]), mstar, "o", color=STYLE["F+J"][0], ms=8)
        else:  # lower bound: not reached at the largest tested m
            ax.plot(int(r["facts"]), mmax, "^", color=STYLE["F+J"][0], ms=8, mfc="none")
        ax.annotate(
            r["world"],
            (int(r["facts"]), mstar or mmax),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
        )
    ax.plot([], [], "o", color=STYLE["F+J"][0], label="trained crossover m* (F+J matches F+B)")
    ax.plot([], [], "^", color=STYLE["F+J"][0], mfc="none", label="not reached: m* above this")
    ax.set(xscale="log", yscale="log", xlabel="facts in the world", ylabel="join budget multiplier m")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig_phrasing(pts: dict, path: Path, world: str = "tiny") -> Path | None:
    series = [(c, mm) for (w, c, mm) in sorted(pts) if w == world and c in ("F+B", "F+B+J")]
    if not series:
        return None
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for c, mm in series:
        ms = pts[(world, c, mm)]
        for side, style in (("A", "-"), ("B", "--")):
            y = []
            for b in BINS:
                v = [m["probes"][side]["backward"]["by_bin"][b]["exact"] for m in ms
                     if b in m["probes"][side]["backward"]["by_bin"]]  # fmt: skip
                y.append(100 * sum(v) / len(v) if v else float("nan"))
            lab = (
                f"{c}"
                + (f" m={mm:g}" if c == "F+B+J" else "")
                + (" train phrasing" if side == "A" else " query phrasing")
            )
            ax.plot(BINS, y, style, marker="o", label=lab)
    ax.set(xlabel="backward list length", ylabel="exact-set recall (%)", ylim=(0, 105),
           title="Backward lists: training vs. query phrasing")  # fmt: skip
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def read_cost(results_dir: Path) -> list[dict]:
    p = results_dir / "cost_analysis.csv"
    if not p.is_file():
        return []
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


TINY_JOIN_EXPS = ("killtest2", "v3_m2", "v3_m4", "v3_m8")


def make_v3_report(runs: list[dict], out_dir: Path) -> list[Path]:
    pts = v3.points(runs)
    if not any(m["exp"].startswith("v3_") for m in runs):
        return []
    cost = read_cost(out_dir)
    fdir, tdir = out_dir / "figures" / "v3", out_dir / "tables" / "v3"
    tdir.mkdir(parents=True, exist_ok=True)
    written = [p for p in (fig_crossover(pts, fdir / "crossover_tiny.png"),
                           fig_crossover_vs_world(pts, cost, fdir / "crossover_vs_world.png"),
                           fig_phrasing(pts, fdir / "phrasing.png")) if p]  # fmt: skip
    for name, md in (("crossover_tiny", v3.crossover_table(pts, "tiny")),
                     ("crossover_smoke", v3.crossover_table(pts, "smoke")),
                     ("hypotheses_v3", v3.hypotheses_v3_table(v3.check_v3(pts, cost))),
                     ("join_split", join_split_table([m for m in runs if m["exp"] in TINY_JOIN_EXPS]))):  # fmt: skip
        if md:
            (tdir / f"{name}.md").write_text(md, encoding="utf-8")
            written.append(tdir / f"{name}.md")
    return written
