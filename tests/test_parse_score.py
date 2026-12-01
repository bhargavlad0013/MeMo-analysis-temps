"""List parsing edge cases and scoring (exact, exact-set, F1)."""

from __future__ import annotations

import pytest

from ixmem.eval.parse import NameIndex, normalize_name, parse_answer, split_list
from ixmem.eval.score import score, set_f1

ENTS = [
    {"id": "p1", "type": "person", "name": "Riya Sen"},
    {"id": "p2", "type": "person", "name": "Kabir Das"},
    {"id": "p3", "type": "person", "name": "Rao Mehta"},
    {"id": "p4", "type": "person", "name": "Andor Vale"},
    {"id": "c1", "type": "city", "name": "Pune"},
]
IDX = NameIndex(ENTS)


def test_normalize():
    assert normalize_name("  Rao   MEHTA. ") == "rao mehta"


@pytest.mark.parametrize(
    "raw,expected",
    [
        (" Riya Sen, Kabir Das, Rao Mehta", ["p1", "p2", "p3"]),
        (" Riya Sen, Kabir Das and Rao Mehta", ["p1", "p2", "p3"]),
        (" Riya Sen, Kabir Das, and Rao Mehta.", ["p1", "p2", "p3"]),
        (" Riya Sen, Kabir Das,", ["p1", "p2"]),  # trailing comma
        (" Riya Sen, Riya Sen, Kabir Das", ["p1", "p2"]),  # duplicates
        (" Riya Sen, Zork Blah", ["p1", "UNK:zork blah"]),  # unknown names kept as wrong items
        (" Andor Vale, Rao Mehta", ["p4", "p3"]),  # 'and' inside a word is not a separator
        (" Rao Mehta\nQ: something else", ["p3"]),  # only the first line counts
        ("", []),
    ],
)
def test_parse_lists(raw, expected):
    assert parse_answer(raw, "person", IDX, is_set=True) == expected


def test_parse_single_and_year():
    assert parse_answer(" Pune", "city", IDX, is_set=False) == ["c1"]
    assert parse_answer(" Pune, Riya Sen", "city", IDX, is_set=False) == ["c1"]
    assert parse_answer(" 1987", "year", IDX, is_set=False) == ["1987"]
    assert parse_answer(" in 1987.", "year", IDX, is_set=False) == ["1987"]
    assert parse_answer(" unknown", "year", IDX, is_set=False) == []


def test_split_list():
    assert split_list("a, b and c") == ["a", "b", "c"]


def test_scores():
    assert score(["p1", "p2"], ["p2", "p1"], True)["correct"]
    s = score(["p1"], ["p1", "p2"], True)
    assert not s["correct"] and s["f1"] == pytest.approx(2 / 3)
    assert score(["c1"], ["c1"], False)["correct"]
    assert not score([], ["c1"], False)["correct"]
    assert set_f1([], []) == 1.0
    assert set_f1(["x"], []) == 0.0
    assert set_f1(["p1", "UNK:x"], ["p1"]) == pytest.approx(2 / 3)
