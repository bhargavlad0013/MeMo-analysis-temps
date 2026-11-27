"""Template sets A and B are disjoint; every relation has >= 4 A and >= 2 B templates in both forms."""

from __future__ import annotations

import string

from ixmem.cards.templates import (
    BACKWARD,
    CONDITIONS,
    FORWARD,
    INTERSECT,
    ROLE_PHRASES,
    SHARED,
    all_templates,
    normalize,
)
from ixmem.world.schema import BACKWARD_RELATIONS, RELATIONS


def _fields(t: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(t) if f}


def test_every_relation_has_enough_templates():
    for fam, rels in ((FORWARD, list(RELATIONS)), (BACKWARD, list(BACKWARD_RELATIONS))):
        for r in rels:
            d = fam[r]
            assert len(d["A_stmt"]) >= 4 and len(d["A_qa"]) >= 4, r
            assert len(d["B_stmt"]) >= 2 and len(d["B_qa"]) >= 2, r
    for d in SHARED.values():
        assert len(d["A_stmt"]) >= 4 and len(d["A_qa"]) >= 4
        assert len(d["B_stmt"]) >= 2 and len(d["B_qa"]) >= 2
    assert len(INTERSECT["A_qa"]) >= 4 and len(INTERSECT["B_qa"]) >= 2


def test_a_and_b_disjoint_strings_and_normalized():
    a, b = all_templates("A"), all_templates("B")
    assert not set(a) & set(b)
    assert not {normalize(t) for t in a} & {normalize(t) for t in b}


def test_placeholders():
    for fam, subj, val in ((FORWARD, "s", "o"), (SHARED, "s", "l")):
        for d in fam.values():
            for k, ts in d.items():
                for t in ts:
                    f = _fields(t)
                    assert subj in f, t
                    assert (val in f) == k.endswith("stmt"), t
    for d in BACKWARD.values():
        for k, ts in d.items():
            for t in ts:
                f = _fields(t)
                assert "o" in f and (("l" in f) == k.endswith("stmt")), t
    for ts in INTERSECT.values():
        for t in ts:
            assert {"c1", "c2"} <= _fields(t)
    for d in ROLE_PHRASES.values():
        for side in "AB":
            assert all(_fields(t) == {"s"} for t in d[side])
    for d in CONDITIONS.values():
        for side in "AB":
            assert all(_fields(t) == {"o"} for t in d[side])
