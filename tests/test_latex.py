"""LaTeX report inputs: markdown tables convert to escaped booktabs tables; macros resolve."""

from __future__ import annotations

from ixmem.report.latex import md_table_to_latex, tex_escape


def test_escape():
    assert tex_escape("F+J_oracle 5% a&b #1") == r"F+J\_oracle 5\% a\&b \#1"


def test_md_table_to_latex():
    md = "| condition | acc |\n| --- | --- |\n| F+J_oracle | 12.5 |\n| F | – |\n\nAccuracy (%) note.\n"
    tex = md_table_to_latex(md)
    assert r"\toprule" in tex and r"\bottomrule" in tex
    assert r"F+J\_oracle & 12.5 \\" in tex
    assert r"F & -- \\" in tex
    assert r"Accuracy (\%) note." in tex
