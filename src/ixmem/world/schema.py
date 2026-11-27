"""Entity types and relations of the fictional world (SPEC.md §4.1)."""

from __future__ import annotations

from dataclasses import dataclass

ENTITY_TYPES = ("person", "city", "company", "university", "instrument", "country")
YEAR = "year"  # literal object type


@dataclass(frozen=True)
class Relation:
    name: str
    subject_type: str
    object_type: str
    popularity: str  # "zipf" | "uniform"
    backward: bool  # has shared values -> gets backward cards and bwd questions


RELATIONS: dict[str, Relation] = {
    r.name: r
    for r in [
        Relation("born_in", "person", "city", "zipf", True),
        Relation("works_at", "person", "company", "zipf", True),
        Relation("studied_at", "person", "university", "zipf", True),
        Relation("plays", "person", "instrument", "zipf", True),
        Relation("mentor", "person", "person", "uniform", False),
        Relation("birth_year", "person", YEAR, "uniform", False),
        Relation("headquartered_in", "company", "city", "zipf", True),
        Relation("founded_year", "company", YEAR, "uniform", False),
        Relation("in_country", "city", "country", "uniform", False),
    ]
}

BACKWARD_RELATIONS = tuple(r for r, rel in RELATIONS.items() if rel.backward)
# Relations whose subjects are persons and whose values are shared (used by intersect questions).
PERSON_BACKWARD_RELATIONS = tuple(r for r in BACKWARD_RELATIONS if RELATIONS[r].subject_type == "person")


def entity_id(etype: str, i: int) -> str:
    return f"{etype}_{i:04d}"
