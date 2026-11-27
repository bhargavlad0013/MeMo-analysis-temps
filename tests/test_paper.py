"""Paper integrity: every citation is in refs.bib; `ixmem paper` replaces every token from files."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from ixmem.report.paper_fill import TOKEN, fill_paper

ROOT = Path(__file__).resolve().parents[1]


def test_citations_are_in_refs_bib():
    bib = (ROOT / "paper/refs.bib").read_text(encoding="utf-8")
    keys = set(re.findall(r"@misc\{([^,]+),", bib))
    assert len(keys) == 13
    cited = set(
        re.findall(
            r"@([a-z0-9]+)",
            re.sub(r"<!--.*?-->", "", (ROOT / "paper/main.md").read_text(encoding="utf-8"), flags=re.S),
        )
    )
    assert cited, "no citations found"
    assert cited <= keys, cited - keys


def test_fill_paper_without_results(tmp_path):
    paper = tmp_path / "paper"
    paper.mkdir()
    shutil.copy(ROOT / "paper/main.md", paper / "main.md")
    out = fill_paper(tmp_path / "results", paper)
    text = out.read_text(encoding="utf-8")
    assert not TOKEN.search(text)
    assert "not available" in text


def test_fill_paper_inserts_tables_and_figures(tmp_path):
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "main.md").write_text("A {{table:budget}} B {{fig:killtest}}", encoding="utf-8")
    (tmp_path / "results/tables/killtest").mkdir(parents=True)
    (tmp_path / "results/figures/killtest").mkdir(parents=True)
    (tmp_path / "results/tables/killtest/budget.md").write_text("| x |\n", encoding="utf-8")
    (tmp_path / "results/figures/killtest/killtest.png").write_bytes(b"\x89PNG")
    text = fill_paper(tmp_path / "results", paper).read_text(encoding="utf-8")
    assert "| x |" in text and "![killtest](figures/killtest.png)" in text
    assert (paper / "figures/killtest.png").is_file()
