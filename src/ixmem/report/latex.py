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


def md_table_to_latex(md: str) -> str:
    """A markdown table (+ trailing note line) -> booktabs tabular wrapped in a resizebox."""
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
    out = [r"\resizebox{\linewidth}{!}{%", rf"\begin{{tabular}}{{{spec}}}", r"\toprule"]
    out.append(" & ".join(rf"\textbf{{{_header(h)}}}" for h in header) + r" \\")
    out.append(r"\midrule")
    out += [" & ".join(tex_escape(c) for c in r) + r" \\" for r in body]
    out += [r"\bottomrule", r"\end{tabular}}"]
    if note:
        out.append(rf"\par\smallskip{{\footnotesize {tex_escape(note)}}}")
    return "\n".join(out) + "\n"


def _def(name: str, value: str) -> str:
    return rf"\expandafter\def\csname {name}\endcsname{{{value}}}"


def _p(x: float) -> str:
    return f"{100 * x:.1f}"


def build_macros(runs: list[dict]) -> str:
    """Accessor macros + one \\csname definition per number used in the report."""
    defs: list[str] = []
    conds = sorted({m["condition"] for m in runs}, key=lambda c: list(COND_KEY).index(c))
    for c in conds:
        k, ms = COND_KEY[c], [m for m in runs if m["condition"] == c]
        for t in QUESTION_TYPES:
            for r in ("oracle", "direct"):
                for T in ("1", "2", "3", "4"):
                    vals = [
                        m["accuracy"][t][r][T]["acc"]
                        for m in ms
                        if t in m["accuracy"] and T in m["accuracy"][t].get(r, {})
                    ]
                    if vals:
                        sfx = "" if T == "4" else f"@T{T}"
                        defs += [_def(f"res@{k}@{t}@{r}{sfx}", _p(mean(vals))),
                                 _def(f"resmin@{k}@{t}@{r}{sfx}", _p(min(vals))),
                                 _def(f"resmax@{k}@{t}@{r}{sfx}", _p(max(vals)))]  # fmt: skip
        for side in ("A", "B"):
            defs.append(_def(f"pf@{k}@{side}", _p(mean(m["probes"][side]["forward"]["overall"] for m in ms))))
            for b in bin_labels():
                vals = [
                    m["probes"][side]["backward"]["by_bin"][b]["exact"]
                    for m in ms
                    if b in m["probes"][side]["backward"]["by_bin"]
                ]
                if vals:
                    defs.append(_def(f"pi@{k}@{side}@{b}", _p(mean(vals))))
            for m in ms:
                for rel, v in m["probes"][side]["forward"]["by_relation"].items():
                    defs.append(_def(f"pfrel@{k}@{m['seed']}@{side}@{rel}", _p(v["acc"])))
        defs.append(_def(f"cov@{k}", _p(mean(m["coverage"]["joinable"] for m in ms))))
        for m in ms:
            defs.append(_def(f"cov@{k}@{m['seed']}", _p(m["coverage"]["joinable"])))
            defs.append(_def(f"epochs@{k}@{m['seed']}", str(m["train"]["epochs"])))
        defs.append(_def(f"tok@{k}", f"{ms[0]['budget']['tokens']:,}".replace(",", "{,}")))
        em = [m for m in ms if m.get("error_model")]
        if em:
            defs.append(_def(f"mae@{k}", _p(mean(m["error_model"]["mean_abs_error"] for m in em))))
            for t in em[0]["error_model"]["by_type"]:
                defs.append(
                    _def(f"emp@{k}@{t}", _p(mean(m["error_model"]["by_type"][t]["predicted"] for m in em)))
                )
                defs.append(
                    _def(f"emo@{k}@{t}", _p(mean(m["error_model"]["by_type"][t]["observed"] for m in em)))
                )
        attr: dict[str, int] = defaultdict(int)
        for m in ms:
            a = m["failure_attribution"].get("4", {})
            attr["wrong"] += a.get("total_wrong", 0)
            for lab, n in a.get("labels", {}).items():
                attr[lab] += n
        for lab, n in attr.items():
            defs.append(_def(f"attr@{k}@{lab.replace('_', '')}", str(n)))
    b0 = runs[0]["budget"]["B0"]
    b1 = runs[0]["budget"]["B1"]
    train = [m["train"]["train_time_s"] for m in runs]
    evals = [m["eval"]["time_s"] for m in runs]
    defs += [
        _def("Bzero", f"{b0:,}".replace(",", "{,}")), _def("Bone", f"{b1:,}".replace(",", "{,}")),
        _def("BJ", f"{b1 - b0:,}".replace(",", "{,}")), _def("Bratio", f"{100 * (b1 - b0) / b0:.0f}"),
        _def("nruns", str(len(runs))), _def("nseeds", str(len({m['seed'] for m in runs}))),
        _def("trainmin", f"{min(train) / 60:.1f}"), _def("trainmax", f"{max(train) / 60:.1f}"),
        _def("traintotal", f"{sum(train) / 3600:.1f}"), _def("evalmax", f"{max(evals):.0f}"),
        _def("vrammax", f"{max(m['train']['peak_vram_gb'] or 0 for m in runs):.2f}"),
        _def("vrammin", f"{min(m['train']['peak_vram_gb'] or 0 for m in runs):.2f}"),
        _def("gpu", tex_escape(runs[0]["train"].get("gpu_name") or "CPU")),
        _def("ntest", str(runs[0]["n_test_questions"])),
    ]  # fmt: skip
    h = check_hypotheses(runs)
    if "H4" in h:
        defs += [_def("maeall", _p(h["H4"]["mae"])), _def("ncells", str(len(h["H4"]["cells"]))),
                 _def("ncellsover", str(len(h["H4"]["cells_over_10"])))]  # fmt: skip
    if "H3" in h:
        defs.append(_def("spearman", f"{h['H3']['spearman']:.2f}"))
    for name in ("H1", "H2", "H3", "H4"):
        if name in h:
            defs.append(_def(f"counter@{name}", "yes" if h[name]["counter_met"] else "no"))
    split = coverage_split(runs)
    if split:
        for c, by_t in split.items():
            for t in JOIN_KINDS:
                for r in ("direct", "oracle"):
                    for part in ("covered", "uncovered"):
                        cell = by_t.get(t, {}).get(r, {}).get(part)
                        if cell and cell[1]:
                            defs.append(_def(f"cs@{COND_KEY[c]}@{t}@{r}@{part}", _p(cell[0] / cell[1])))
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
"""
    return accessors + "\n".join(defs) + "\n"


def write_latex_inputs(
    runs_dir: Path, results_dir: Path, latex_dir: Path, paper_dir: Path, exp: str
) -> list[Path]:
    runs = by_exp(load_runs(runs_dir)).get(exp, [])
    if not runs:
        raise FileNotFoundError(f"no runs for exp {exp!r} in {runs_dir}")
    gen = latex_dir / "generated"
    (gen / "tables").mkdir(parents=True, exist_ok=True)
    (latex_dir / "figures").mkdir(parents=True, exist_ok=True)
    written = [gen / "macros.tex"]
    (gen / "macros.tex").write_text(build_macros(runs), encoding="utf-8")
    for md in sorted((results_dir / "tables" / exp).glob("*.md")):
        p = gen / "tables" / f"{md.stem}.tex"
        p.write_text(md_table_to_latex(md.read_text(encoding="utf-8")), encoding="utf-8")
        written.append(p)
    for png in sorted((results_dir / "figures" / exp).glob("*.png")):
        shutil.copy2(png, latex_dir / "figures" / png.name)
        written.append(latex_dir / "figures" / png.name)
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
