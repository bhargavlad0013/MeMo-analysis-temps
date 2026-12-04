"""`ixmem latex`: generated inputs for the LaTeX report (latex/) and the PDF build.

Every number in the report body is a macro written here from results/runs/* (CLAUDE.md: never type a result
by hand). Generated files: latex/generated/macros.tex, latex/generated/tables/*.tex; figures and refs.bib
are copied in. The PDF is built with latexmk into latex/build/ and copied to the project root.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from statistics import mean

from ixmem.config import JOIN_KINDS, QUESTION_TYPES
from ixmem.report.analysis import coverage_split
from ixmem.report.collect import by_exp, load_runs
from ixmem.report.hypotheses import check_hypotheses
from ixmem.world.stats import bin_labels

COND_KEY = {"F": "F", "F+B": "FB", "F+J": "FJ", "F+B+J": "FBJ", "F+J_oracle": "FJo"}
LATEX_SPECIAL = {
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "$": r"\$",
    "–": "--",
    "~": r"\textasciitilde{}",
}


def tex_escape(s: str) -> str:
    return "".join(LATEX_SPECIAL.get(ch, ch) for ch in s)


def _header(h: str) -> str:
    """Escape a header cell, rendering the probe symbols p_f / p_i as math."""
    parts = re.split(r"(p_[fi])", h)
    return "".join(f"${x}$" if re.fullmatch(r"p_[fi]", x) else tex_escape(x) for x in parts)


def md_table_to_latex(md: str, long: bool = False) -> str:
    """A markdown table (+ trailing note line) -> booktabs tabular wrapped in a resizebox, or (long=True) a
    page-breaking longtable with the header repeated on every page."""
    lines = [ln for ln in md.strip().splitlines() if ln.strip()]
    rows = [ln for ln in lines if ln.lstrip().startswith("|")]
    note = " ".join(ln.strip() for ln in lines if not ln.lstrip().startswith("|"))
    cells = [
        [c.strip() for c in r.strip().strip("|").split("|")]
        for r in rows
        if not re.match(r"^\|\s*-+", r.strip())
    ]
    header, body = cells[0], cells[1:]
    spec = "l" * min(2, len(header)) + "r" * (len(header) - min(2, len(header)))
    head = " & ".join(rf"\textbf{{{_header(h)}}}" for h in header) + r" \\"
    if long:
        out = [rf"\begin{{longtable}}{{{spec}}}", r"\toprule", head, r"\midrule", r"\endhead"]
    else:
        out = [
            r"\resizebox{\linewidth}{!}{%",
            rf"\begin{{tabular}}{{{spec}}}",
            r"\toprule",
            head,
            r"\midrule",
        ]
    out += [" & ".join(tex_escape(c) for c in r) + r" \\" for r in body]
    out += [r"\bottomrule", r"\end{longtable}" if long else r"\end{tabular}}"]
    if note:
        out.append(rf"\par\smallskip{{\footnotesize {tex_escape(note)}}}")
    return "\n".join(out) + "\n"


def _def(name: str, value: str) -> str:
    return rf"\expandafter\def\csname {name}\endcsname{{{value}}}"


def _p(x: float) -> str:
    return f"{100 * x:.1f}"


def build_defs(runs: list[dict], prefix: str = "") -> list[str]:
    """One csname definition per number; names get an `<exp>:` prefix except for the v1 kill test."""

    defs: list[str] = []

    def d(name: str, value: str) -> str:
        return _def(prefix + name, value)

    conds = sorted({m["condition"] for m in runs}, key=lambda c: list(COND_KEY).index(c))
    for c in conds:
        k, ms = COND_KEY[c], [m for m in runs if m["condition"] == c]
        for t in QUESTION_TYPES:
            for r in ("oracle", "direct", "oracle_filter"):
                for T in ("1", "2", "3", "4", "1000"):
                    vals = [
                        m["accuracy"][t][r][T]["acc"]
                        for m in ms
                        if t in m["accuracy"] and T in m["accuracy"][t].get(r, {})
                    ]
                    if vals:
                        sfx = "" if T in ("4", "1000") else f"@T{T}"
                        defs += [d(f"res@{k}@{t}@{r}{sfx}", _p(mean(vals))),
                                 d(f"resmin@{k}@{t}@{r}{sfx}", _p(min(vals))),
                                 d(f"resmax@{k}@{t}@{r}{sfx}", _p(max(vals)))]  # fmt: skip
        for side in ("A", "B"):
            defs.append(d(f"pf@{k}@{side}", _p(mean(m["probes"][side]["forward"]["overall"] for m in ms))))
            for b in bin_labels():
                vals = [
                    m["probes"][side]["backward"]["by_bin"][b]["exact"]
                    for m in ms
                    if b in m["probes"][side]["backward"]["by_bin"]
                ]
                if vals:
                    defs.append(d(f"pi@{k}@{side}@{b}", _p(mean(vals))))
            for m in ms:
                for rel, v in m["probes"][side]["forward"]["by_relation"].items():
                    defs.append(d(f"pfrel@{k}@{m['seed']}@{side}@{rel}", _p(v["acc"])))
        defs.append(d(f"cov@{k}", _p(mean(m["coverage"]["joinable"] for m in ms))))
        for m in ms:
            defs.append(d(f"cov@{k}@{m['seed']}", _p(m["coverage"]["joinable"])))
            defs.append(d(f"epochs@{k}@{m['seed']}", str(m["train"]["epochs"])))
        defs.append(d(f"tok@{k}", f"{ms[0]['budget']['tokens']:,}".replace(",", "{,}")))
        em = [m for m in ms if m.get("error_model")]
        if em:
            defs.append(d(f"mae@{k}", _p(mean(m["error_model"]["mean_abs_error"] for m in em))))
            for t in em[0]["error_model"]["by_type"]:
                defs.append(
                    d(f"emp@{k}@{t}", _p(mean(m["error_model"]["by_type"][t]["predicted"] for m in em)))
                )
                defs.append(
                    d(f"emo@{k}@{t}", _p(mean(m["error_model"]["by_type"][t]["observed"] for m in em)))
                )
        for m_r in ("oracle", "direct", "oracle_filter"):
            for t in QUESTION_TYPES:
                calls = [
                    m["mean_memory_calls"][m_r][t]
                    for m in ms
                    if t in m.get("mean_memory_calls", {}).get(m_r, {})
                ]
                if calls:
                    defs.append(d(f"calls@{k}@{m_r}@{t}", f"{mean(calls):.1f}"))
        e2 = [m for m in ms if m.get("error_model_v2")]
        if e2:
            defs.append(d(f"maeii@{k}", _p(mean(m["error_model_v2"]["mean_abs_error"] for m in e2))))
            defs.append(
                d(f"maeiim@{k}", _p(mean(m["error_model_v2"]["mean_abs_error_multistep"] for m in e2)))
            )
            defs.append(d(f"maeim@{k}", _p(mean(m["error_model"]["mean_abs_error_multistep"] for m in e2))))
            for t in e2[0]["error_model_v2"]["by_type"]:
                defs.append(
                    d(f"empii@{k}@{t}", _p(mean(m["error_model_v2"]["by_type"][t]["predicted"] for m in e2)))
                )
        kinds = [m["train"].get("best_train_probe_kinds") or {} for m in ms]
        for kind in ("forward", "backward", "join"):
            vals = [x[kind] for x in kinds if kind in x]
            if vals:
                defs.append(d(f"kind@{k}@{kind}", _p(mean(vals))))
        attr: dict[str, int] = defaultdict(int)
        for m in ms:
            a = m["failure_attribution"].get("4", {})
            attr["wrong"] += a.get("total_wrong", 0)
            for lab, n in a.get("labels", {}).items():
                attr[lab] += n
        for lab, n in attr.items():
            defs.append(d(f"attr@{k}@{lab.replace('_', '')}", str(n)))
    b0 = runs[0]["budget"]["B0"]
    b1 = runs[0]["budget"]["B1"]
    train = [m["train"]["train_time_s"] for m in runs]
    evals = [m["eval"]["time_s"] for m in runs]
    defs += [
        d("Bzero", f"{b0:,}".replace(",", "{,}")), d("Bone", f"{b1:,}".replace(",", "{,}")),
        d("BJ", f"{b1 - b0:,}".replace(",", "{,}")), d("Bratio", f"{100 * (b1 - b0) / b0:.0f}"),
        d("nruns", str(len(runs))), d("nseeds", str(len({m['seed'] for m in runs}))),
        d("trainmin", f"{min(train) / 60:.1f}"), d("trainmax", f"{max(train) / 60:.1f}"),
        d("traintotal", f"{sum(train) / 3600:.1f}"), d("evalmax", f"{max(evals):.0f}"),
        d("vrammax", f"{max(m['train']['peak_vram_gb'] or 0 for m in runs):.2f}"),
        d("vrammin", f"{min(m['train']['peak_vram_gb'] or 0 for m in runs):.2f}"),
        d("gpu", tex_escape(runs[0]["train"].get("gpu_name") or "CPU")),
        d("ntest", str(runs[0]["n_test_questions"])),
    ]  # fmt: skip
    h = check_hypotheses(runs)
    if "H4" in h:
        defs += [d("maeall", _p(h["H4"]["mae"])), d("ncells", str(len(h["H4"]["cells"]))),
                 d("ncellsover", str(len(h["H4"]["cells_over_10"])))]  # fmt: skip
    if "H3" in h:
        defs.append(d("spearman", f"{h['H3']['spearman']:.2f}"))
    for name in ("H1", "H2", "H3", "H4"):
        if name in h:
            defs.append(d(f"counter@{name}", "yes" if h[name]["counter_met"] else "no"))
    split = coverage_split(runs)
    if split:
        for c, by_t in split.items():
            for t in JOIN_KINDS:
                for r in ("direct", "oracle"):
                    for part in ("covered", "uncovered"):
                        cell = by_t.get(t, {}).get(r, {}).get(part)
                        if cell and cell[1]:
                            defs.append(d(f"cs@{COND_KEY[c]}@{t}@{r}@{part}", _p(cell[0] / cell[1])))
    e2all = [m for m in runs if m.get("error_model_v2")]
    if e2all:
        defs += [d("maeiiall", _p(mean(m["error_model_v2"]["mean_abs_error"] for m in e2all))),
                 d("maeiiallm", _p(mean(m["error_model_v2"]["mean_abs_error_multistep"] for m in e2all))),
                 d("maeiallm", _p(mean(m["error_model"]["mean_abs_error_multistep"] for m in e2all))),
                 d("maeiall", _p(mean(m["error_model"]["mean_abs_error"] for m in e2all)))]  # fmt: skip
    epochs = [m["train"]["epochs"] for m in runs]
    defs += [d("epochsmin", str(min(epochs))), d("epochsmax", str(max(epochs)))]
    return defs


def v3_defs(runs: list[dict], cost_rows: list[dict]) -> list[str]:
    """`v3:` numbers across experiments: best reasoner per (condition, m, type), coverage, compute, m*, cost."""
    from ixmem.report import v3

    defs: list[str] = []
    pts = v3.points(runs)
    for (w, c, mm), ms in pts.items():
        if c not in COND_KEY:
            continue
        k = f"v3:{'' if w == 'tiny' else w + '@'}{COND_KEY[c]}@m{mm:g}"
        for t in ("intersect", "shared", "chain2", "chain3"):
            b = v3.best(ms, t)
            if b:
                defs += [_def(f"{k}@{t}", _p(b["mean"])), _def(f"{k}@{t}@min", _p(b["min"])),
                         _def(f"{k}@{t}@max", _p(b["max"])), _def(f"{k}@{t}@r", v3.R_LABEL[b["reasoner"]])]  # fmt: skip
        cp = v3.compute(ms)
        defs += [_def(f"{k}@cov", _p(cp["coverage"])), _def(f"{k}@epochs", f"{cp['epochs']:.1f}"),
                 _def(f"{k}@ttok", f"{cp['total_tokens'] / 1e6:.2f}"), _def(f"{k}@seeds", str(len(ms)))]  # fmt: skip
    for r in cost_rows:
        w = r["world"]
        defs += [_def(f"v3:cost@{w}@{key}", f"{float(r[key]):.1f}") for key in
                 ("m_uniform_50", "m_uniform_90", "m_uniform_100", "m_oracle")]  # fmt: skip
        defs += [_def(f"v3:cost@{w}@dB", f"{int(r['dB']):,}".replace(",", "{,}")),
                 _def(f"v3:cost@{w}@facts", f"{int(r['facts']):,}".replace(",", "{,}"))]  # fmt: skip
        n_facts, n_comp = int(r["facts"]), int(r["pool_compositions"])
        defs += [_def(f"v3:cost@{w}@comp_per_fact", f"{n_comp / n_facts:.1f}"),
                 _def(f"v3:cost@{w}@tok_per_comp", f"{float(r['pool_tokens']) / n_comp:.0f}"),
                 _def(f"v3:cost@{w}@dB_per_fact", f"{int(r['dB']) / n_facts:.0f}")]  # fmt: skip
        mstar, mmax = v3.crossover_m(pts, w)
        if mmax is not None:
            defs.append(_def(f"v3:mstar@{w}", f"{mstar:g}" if mstar else f"$>{mmax:g}$"))
    from ixmem.report.join_diag import fmt_pct, join_split
    from ixmem.report.v3_figs import TINY_JOIN_EXPS

    for (c, mm, t), by in join_split([m for m in runs if m["exp"] in TINY_JOIN_EXPS]).items():
        defs += [_def(f"v3:js@{COND_KEY[c]}@m{mm:g}@{t}@{col}", fmt_pct(v)) for col, v in by.items()]
    lab = {True: "yes", False: "no", None: "not testable yet", "yes": "yes (partial data)"}
    for c in v3.check_v3(pts, cost_rows):
        defs.append(_def(f"v3:counter@{c['id']}", lab[c["met"]]))
    return defs


def build_macros(groups: dict[str, list[dict]], cost_rows: list[dict] | None = None) -> str:
    """Accessors + definitions for every experiment (v1 kill test unprefixed, others `<exp>:`)."""
    defs: list[str] = []
    for exp, runs in sorted(groups.items()):
        defs += build_defs(runs, "" if exp == "killtest" else f"{exp}:")
    if cost_rows or any(e.startswith("v3_") for e in groups):
        defs += v3_defs([m for rs in groups.values() for m in rs], cost_rows or [])
    accessors = r"""% generated by `ixmem latex` from results/runs/*/metrics.json -- do not edit by hand
\newcommand{\getnum}[1]{\ifcsname #1\endcsname\csname #1\endcsname\else\textbf{??}\fi}
\newcommand{\res}[3]{\getnum{res@#1@#2@#3}}            % mean accuracy (%), T=4: cond, type, reasoner
\newcommand{\resmin}[3]{\getnum{resmin@#1@#2@#3}}
\newcommand{\resmax}[3]{\getnum{resmax@#1@#2@#3}}
\newcommand{\resT}[4]{\getnum{res@#1@#2@#3@T#4}}       % accuracy at max_turns = #4
\newcommand{\pf}[2]{\getnum{pf@#1@#2}}                 % forward probe: cond, side A/B
\newcommand{\pib}[3]{\getnum{pi@#1@#2@#3}}             % backward probe exact-set: cond, side, bin
\newcommand{\pfrel}[4]{\getnum{pfrel@#1@#2@#3@#4}}     % cond, seed, side, relation
\newcommand{\cov}[1]{\getnum{cov@#1}}
\newcommand{\covs}[2]{\getnum{cov@#1@#2}}
\newcommand{\tok}[1]{\getnum{tok@#1}}
\newcommand{\mae}[1]{\getnum{mae@#1}}
\newcommand{\emp}[2]{\getnum{emp@#1@#2}}
\newcommand{\emo}[2]{\getnum{emo@#1@#2}}
\newcommand{\attr}[2]{\getnum{attr@#1@#2}}
\newcommand{\epochsof}[2]{\getnum{epochs@#1@#2}}
\newcommand{\cs}[4]{\getnum{cs@#1@#2@#3@#4}}           % coverage split: cond, type, reasoner, covered/uncovered
\newcommand{\counterof}[1]{\getnum{counter@#1}}
\newcommand{\num}[1]{\getnum{#1}}
\newcommand{\X}[2]{\getnum{#1:#2}}  % number of another experiment
\newcommand{\V}[1]{\getnum{v3:#1}}  % v3 cross-experiment number (best reasoner, cost, m*)
"""
    return accessors + "\n".join(defs) + "\n"


def write_latex_inputs(runs_dir: Path, results_dir: Path, latex_dir: Path, paper_dir: Path) -> list[Path]:
    """Regenerate latex/generated/ and latex/figures/ for every experiment that has runs."""
    groups = by_exp(load_runs(runs_dir))
    if not groups:
        raise FileNotFoundError(f"no runs in {runs_dir}")
    gen, figs = latex_dir / "generated", latex_dir / "figures"
    for folder in (gen, figs):  # generated content only: rebuilt from scratch every time
        if folder.exists():
            shutil.rmtree(folder)
    gen.mkdir(parents=True)
    written = [gen / "macros.tex"]
    from ixmem.report.v3_figs import read_cost

    (gen / "macros.tex").write_text(build_macros(groups, read_cost(results_dir)), encoding="utf-8")
    for exp in [*groups, "v3"]:  # v3: cross-experiment tables and figures (results/{tables,figures}/v3)
        (gen / "tables" / exp).mkdir(parents=True, exist_ok=True)
        (figs / exp).mkdir(parents=True, exist_ok=True)
        for md in sorted((results_dir / "tables" / exp).glob("*.md")):
            p = gen / "tables" / exp / f"{md.stem}.tex"
            p.write_text(md_table_to_latex(md.read_text(encoding="utf-8")), encoding="utf-8")
            written.append(p)
        for png in sorted((results_dir / "figures" / exp).glob("*.png")):
            shutil.copy2(png, figs / exp / png.name)
            written.append(figs / exp / png.name)
    timings = Path("docs/experiment_timings.md")
    if timings.is_file():
        rows = [ln for ln in timings.read_text(encoding="utf-8").splitlines() if ln.startswith("|")]
        if len(rows) > 2:
            (gen / "tables" / "experiment_timings.tex").write_text(
                md_table_to_latex("\n".join(rows), long=True), encoding="utf-8"
            )
    shutil.copy2(paper_dir / "refs.bib", latex_dir / "refs.bib")
    written.append(latex_dir / "refs.bib")
    return written


def compile_pdf(latex_dir: Path, main: str, out_pdf: Path) -> Path:
    """latexmk -> latex/build/<main>.pdf, copied to out_pdf. Raises with the log tail on failure."""
    build = latex_dir / "build"
    cmd = [
        "latexmk",
        "-pdf",
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-outdir={build.name}",
        f"{main}.tex",
    ]
    # bibtex runs inside build/, so tell it where refs.bib lives
    env = os.environ | {"BIBINPUTS": str(latex_dir.resolve()) + os.pathsep}
    proc = subprocess.run(
        cmd, cwd=latex_dir, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    pdf = build / f"{main}.pdf"
    if proc.returncode != 0 or not pdf.is_file():
        log = (
            (build / f"{main}.log").read_text(encoding="utf-8", errors="replace")
            if (build / f"{main}.log").is_file()
            else proc.stdout
        )
        raise RuntimeError(f"LaTeX build failed:\n{log[-3000:]}")
    shutil.copy2(pdf, out_pdf)
    return out_pdf
