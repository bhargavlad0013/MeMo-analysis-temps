"""Fact index (KB) and enumeration of compositions with gold answers.

Shared by `questions` (which phrases compositions with template set B and attaches plans) and
`cards/join.py` (which phrases sampled compositions with template set A). This module reads only the
world, never questions, so join sampling stays blind to the test set (SPEC.md §4.6 rule 3).
"""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Any

from ixmem.utils.io import read_jsonl
from ixmem.world.schema import PERSON_BACKWARD_RELATIONS, RELATIONS, YEAR

CHAIN2_PATHS: tuple[tuple[str, ...], ...] = (
    ("mentor", "born_in"),
    ("mentor", "works_at"),
    ("mentor", "studied_at"),
    ("mentor", "plays"),
    ("mentor", "birth_year"),
    ("born_in", "in_country"),
    ("works_at", "headquartered_in"),
    ("works_at", "founded_year"),
    ("headquartered_in", "in_country"),
)
CHAIN3_PATHS: tuple[tuple[str, ...], ...] = (
    ("mentor", "born_in", "in_country"),
    ("works_at", "headquartered_in", "in_country"),
)


@dataclass(frozen=True)
class Composition:
    id: str
    kind: str  # fwd1 | bwd1 | chain2 | chain3 | intersect | shared | compare
    relations: tuple[str, ...]
    anchors: tuple[str, ...]  # entity ids or literal values
    answer: tuple[str, ...]  # gold ids/values; sets are sorted by display name
    answer_is_set: bool
    answer_type: str  # entity type or "year"
    source_fact_ids: tuple[str, ...]


class KB:
    """In-memory fact table with forward and backward indexes."""

    def __init__(self, entities: list[dict[str, Any]], facts: list[dict[str, Any]]):
        self.entities = {e["id"]: e for e in entities}
        self.facts = facts
        self._fwd: dict[tuple[str, str], str] = {}
        self._fwd_fact: dict[tuple[str, str], str] = {}
        bwd: dict[tuple[str, str], list[str]] = defaultdict(list)
        self.by_type: dict[str, list[str]] = defaultdict(list)
        for e in entities:
            self.by_type[e["type"]].append(e["id"])
        for f in facts:
            key = (f["subject"], f["relation"])
            if key in self._fwd:
                raise ValueError(f"relation {f['relation']} must be single-valued; duplicate for {key}")
            self._fwd[key] = f["object"]
            self._fwd_fact[key] = f["id"]
            if RELATIONS[f["relation"]].backward:
                bwd[(f["relation"], f["object"])].append(f["subject"])
        self._bwd = {k: tuple(self.sort_ids(v)) for k, v in bwd.items()}

    @classmethod
    def load(cls, world_dir: Path) -> KB:
        return cls(read_jsonl(world_dir / "entities.jsonl"), read_jsonl(world_dir / "facts.jsonl"))

    # -- lookups
    def name(self, x: str) -> str:
        e = self.entities.get(x)
        return e["name"] if e else x  # literals (years) are their own name

    def type_of(self, x: str) -> str:
        e = self.entities.get(x)
        return e["type"] if e else YEAR

    def sort_ids(self, ids: list[str] | tuple[str, ...]) -> list[str]:
        return sorted(ids, key=lambda i: (self.name(i).lower(), self.name(i)))

    def fwd(self, subject: str, relation: str) -> str | None:
        return self._fwd.get((subject, relation))

    def fwd_fact(self, subject: str, relation: str) -> str:
        return self._fwd_fact[(subject, relation)]

    def bwd(self, relation: str, value: str) -> tuple[str, ...]:
        return self._bwd.get((relation, value), ())

    def bwd_items(self, relation: str) -> list[tuple[str, tuple[str, ...]]]:
        """(value, sorted subjects) for every value of a backward relation that has subjects."""
        return sorted((v, s) for (r, v), s in self._bwd.items() if r == relation)

    def bwd_fact_ids(self, relation: str, value: str) -> tuple[str, ...]:
        return tuple(self.fwd_fact(s, relation) for s in self.bwd(relation, value))


# ---------------------------------------------------------------- enumerators


def iter_fwd1(kb: KB) -> Iterator[Composition]:
    for f in kb.facts:
        r = f["relation"]
        yield Composition(
            id=f"fwd:{r}:{f['subject']}",
            kind="fwd1",
            relations=(r,),
            anchors=(f["subject"],),
            answer=(f["object"],),
            answer_is_set=False,
            answer_type=RELATIONS[r].object_type,
            source_fact_ids=(f["id"],),
        )


def iter_bwd1(kb: KB) -> Iterator[Composition]:
    for r, rel in RELATIONS.items():
        if not rel.backward:
            continue
        for v, subjects in kb.bwd_items(r):
            yield Composition(
                id=f"bwd:{r}:{v}",
                kind="bwd1",
                relations=(r,),
                anchors=(v,),
                answer=subjects,
                answer_is_set=True,
                answer_type=rel.subject_type,
                source_fact_ids=kb.bwd_fact_ids(r, v),
            )


def chain_composition(kb: KB, path: tuple[str, ...], subject: str) -> Composition | None:
    x, fact_ids = subject, []
    for r in path:
        y = kb.fwd(x, r)
        if y is None:
            return None
        fact_ids.append(kb.fwd_fact(x, r))
        x = y
    return Composition(
        id=f"chain:{'>'.join(path)}:{subject}",
        kind=f"chain{len(path)}",
        relations=path,
        anchors=(subject,),
        answer=(x,),
        answer_is_set=False,
        answer_type=RELATIONS[path[-1]].object_type,
        source_fact_ids=tuple(fact_ids),
    )


def iter_chain(kb: KB, paths: tuple[tuple[str, ...], ...]) -> Iterator[Composition]:
    for path in paths:
        for s in kb.by_type[RELATIONS[path[0]].subject_type]:
            c = chain_composition(kb, path, s)
            if c is not None:
                yield c


def iter_intersect(kb: KB, relations: tuple[str, ...] = PERSON_BACKWARD_RELATIONS) -> Iterator[Composition]:
    """{s : r1(s)=a and r2(s)=b} for every relation pair and value pair with a non-empty answer."""
    for r1, r2 in combinations(relations, 2):
        groups: dict[tuple[str, str], list[str]] = defaultdict(list)
        for s in kb.by_type["person"]:
            a, b = kb.fwd(s, r1), kb.fwd(s, r2)
            if a is not None and b is not None:
                groups[(a, b)].append(s)
        for (a, b), members in sorted(groups.items()):
            members_sorted = tuple(kb.sort_ids(members))
            yield Composition(
                id=f"inter:{r1}={a}&{r2}={b}",
                kind="intersect",
                relations=(r1, r2),
                anchors=(a, b),
                answer=members_sorted,
                answer_is_set=True,
                answer_type="person",
                source_fact_ids=tuple(kb.fwd_fact(s, r) for s in members_sorted for r in (r1, r2)),
            )


def shared_composition(kb: KB, relation: str, subject: str) -> Composition | None:
    value = kb.fwd(subject, relation)
    if value is None:
        return None
    others = tuple(s for s in kb.bwd(relation, value) if s != subject)
    if not others:
        return None
    return Composition(
        id=f"shared:{relation}:{subject}",
        kind="shared",
        relations=(relation,),
        anchors=(subject,),
        answer=others,
        answer_is_set=True,
        answer_type=RELATIONS[relation].subject_type,
        source_fact_ids=kb.bwd_fact_ids(relation, value),
    )


def iter_shared(kb: KB, relations: list[str] | tuple[str, ...]) -> Iterator[Composition]:
    for r in relations:
        for s in kb.by_type[RELATIONS[r].subject_type]:
            c = shared_composition(kb, r, s)
            if c is not None:
                yield c


def compare_composition(kb: KB, a: str, b: str, relation: str = "birth_year") -> Composition | None:
    """Who has the smaller year (born earlier)? None if the years tie."""
    ya, yb = kb.fwd(a, relation), kb.fwd(b, relation)
    if ya is None or yb is None or ya == yb or a == b:
        return None
    lo, hi = sorted((a, b))
    winner = a if int(ya) < int(yb) else b
    return Composition(
        id=f"cmp:{relation}:{lo}|{hi}",
        kind="compare",
        relations=(relation,),
        anchors=(lo, hi),
        answer=(winner,),
        answer_is_set=False,
        answer_type=RELATIONS[relation].subject_type,
        source_fact_ids=(kb.fwd_fact(lo, relation), kb.fwd_fact(hi, relation)),
    )


def sample_compare(kb: KB, n: int, r: random.Random, relation: str = "birth_year") -> list[Composition]:
    """Sample up to n distinct compare compositions (pairs with different years)."""
    subjects = kb.by_type[RELATIONS[relation].subject_type]
    seen: dict[str, Composition] = {}
    attempts = 0
    while len(seen) < n and attempts < 50 * n + 1000:
        attempts += 1
        a, b = r.sample(subjects, 2)
        c = compare_composition(kb, a, b, relation)
        if c is not None and c.id not in seen:
            seen[c.id] = c
    return list(seen.values())


def join_compositions(
    kb: KB, kinds: list[str] | tuple[str, ...], shared_relations: list[str] | tuple[str, ...]
) -> list[Composition]:
    """Every valid composition of the join-able kinds, in a deterministic order (sorted by id)."""
    out: list[Composition] = []
    if "chain2" in kinds:
        out += iter_chain(kb, CHAIN2_PATHS)
    if "chain3" in kinds:
        out += iter_chain(kb, CHAIN3_PATHS)
    if "intersect" in kinds:
        out += iter_intersect(kb)
    if "shared" in kinds:
        out += iter_shared(kb, shared_relations)
    return sorted(out, key=lambda c: c.id)
