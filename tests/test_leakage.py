"""The five leakage rules of SPEC.md §4.6."""

from __future__ import annotations

import ast
from pathlib import Path

from ixmem.cards.build import budget_path, cards_path
from ixmem.cards.templates import all_templates, normalize
from ixmem.config import CONDITIONS
from ixmem.utils.io import read_json, read_jsonl

ROOT = Path(__file__).resolve().parents[1]


def test_rule1_templates_disjoint():
    a, b = all_templates("A"), all_templates("B")
    assert not set(a) & set(b)
    assert not {normalize(t) for t in a} & {normalize(t) for t in b}


def _check_no_question_in_cards(env):
    qs = read_jsonl(env.world.out_dir / "questions" / "test.jsonl")
    for cond in CONDITIONS:
        blob = "\n".join(normalize(c["text"]) for c in read_jsonl(cards_path(env, cond, 0)))
        for q in qs:
            assert normalize(q["question"]) not in blob, (cond, q["question"])


def test_rule2_no_test_question_in_cards(smoke_env, tiny_env):
    _check_no_question_in_cards(smoke_env)
    _check_no_question_in_cards(tiny_env)


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module)
    return mods


def _module_path(src: Path, mod: str) -> Path:
    p = src / Path(*mod.split("."))
    return p.with_suffix(".py") if p.with_suffix(".py").is_file() else p / "__init__.py"


def test_rule3_join_does_not_import_questions():
    """join.py, and every ixmem module it imports transitively, must not import ixmem.questions."""
    src = ROOT / "src"
    seen: set[str] = set()
    todo = ["ixmem.cards.join"]
    while todo:
        mod = todo.pop()
        if mod in seen:
            continue
        seen.add(mod)
        for m in _imports(_module_path(src, mod)):
            assert not m.startswith("ixmem.questions"), f"{mod} imports {m}"
            if m.startswith("ixmem."):
                todo.append(m)
    assert "ixmem.world.compose" in seen
    assert "test.jsonl" not in (src / "ixmem/cards/join.py").read_text(encoding="utf-8")


def test_rule4_dev_test_disjoint_compositions(smoke_env, tiny_env):
    for env in (smoke_env, tiny_env):
        d = env.world.out_dir / "questions"
        dev = {q["composition_id"] for q in read_jsonl(d / "dev.jsonl")}
        test = {q["composition_id"] for q in read_jsonl(d / "test.jsonl")}
        assert dev and test and not dev & test


def test_rule5_coverage_reported(smoke_env, tiny_env):
    for env in (smoke_env, tiny_env):
        b = read_json(budget_path(env, 0))
        for cond in CONDITIONS:
            assert {"overall", "joinable", "by_type"} <= set(b[cond]["coverage"])
