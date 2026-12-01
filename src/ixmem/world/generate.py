"""Generate the fictional world deterministically from a WorldConfig (SPEC.md §4.1)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ixmem.config import WorldConfig
from ixmem.utils.io import ensure_dir, write_json, write_jsonl
from ixmem.utils.seed import rng
from ixmem.world.names import generate_names
from ixmem.world.schema import ENTITY_TYPES, RELATIONS, YEAR, entity_id


@dataclass
class World:
    entities: list[dict[str, Any]]
    facts: list[dict[str, Any]]


def zipf_weights(n: int, s: float, r: random.Random) -> list[float]:
    """Weights 1/rank^s, with ranks assigned to values by a seeded permutation."""
    ranks = list(range(1, n + 1))
    r.shuffle(ranks)
    return [1.0 / (rank**s) for rank in ranks]


def _make_entities(cfg: WorldConfig) -> list[dict[str, Any]]:
    from ixmem.utils.tok import get_tokenizer, n_tokens

    tok = get_tokenizer(cfg.names.tokenizer)
    taken: set[str] = set()
    entities: list[dict[str, Any]] = []
    for etype in ENTITY_TYPES:
        n = getattr(cfg.counts, etype)
        names = generate_names(
            rng(cfg.seed, "names", etype),
            n,
            count_tokens=lambda s: n_tokens(tok, s),
            min_tokens=cfg.names.min_tokens,
            max_tokens=cfg.names.max_tokens,
            syllables_min=cfg.names.syllables_min,
            syllables_max=cfg.names.syllables_max,
            taken=taken,
            two_part=(etype == "person"),
            max_attempts=cfg.names.max_attempts,
        )
        for i, name in enumerate(names):
            entities.append({"id": entity_id(etype, i), "type": etype, "name": name})
    return entities


def _assign_mentors(persons: list[str], r: random.Random) -> dict[str, str]:
    """One mentor per person: never self, never a 2-cycle (a->b and b->a)."""
    mentor: dict[str, str] = {}
    for p in persons:
        candidates = [q for q in persons if q != p and mentor.get(q) != p]
        mentor[p] = r.choice(candidates)
    return mentor


def generate_world(cfg: WorldConfig) -> World:
    entities = _make_entities(cfg)
    by_type: dict[str, list[str]] = {t: [] for t in ENTITY_TYPES}
    for e in entities:
        by_type[e["type"]].append(e["id"])

    facts: list[dict[str, Any]] = []

    def add(subject: str, relation: str, obj: str) -> None:
        rel = RELATIONS[relation]
        facts.append(
            {
                "id": f"f{len(facts):06d}",
                "subject": subject,
                "relation": relation,
                "object": obj,
                "subject_type": rel.subject_type,
                "object_type": rel.object_type,
            }
        )

    for relation, rel in RELATIONS.items():
        r = rng(cfg.seed, "relation", relation)
        subjects = by_type[rel.subject_type]
        if relation == "mentor":
            m = _assign_mentors(subjects, r)
            for s in subjects:
                add(s, relation, m[s])
        elif rel.object_type == YEAR:
            lo, hi = cfg.birth_year_range if relation == "birth_year" else cfg.founded_year_range
            for s in subjects:
                add(s, relation, str(r.randint(lo, hi)))
        else:
            values = by_type[rel.object_type]
            if rel.popularity == "zipf":
                cum = _cumulative(zipf_weights(len(values), cfg.zipf_s, r))
                for s in subjects:
                    add(s, relation, r.choices(values, cum_weights=cum, k=1)[0])
            else:
                for s in subjects:
                    add(s, relation, r.choice(values))
    return World(entities=entities, facts=facts)


def _cumulative(weights: list[float]) -> list[float]:
    out, total = [], 0.0
    for w in weights:
        total += w
        out.append(total)
    return out


def generate_and_write(cfg: WorldConfig) -> Path:
    from ixmem.world.stats import world_stats

    world = generate_world(cfg)
    out = ensure_dir(cfg.out_dir)
    write_jsonl(out / "entities.jsonl", world.entities)
    write_jsonl(out / "facts.jsonl", world.facts)
    write_json(out / "stats.json", world_stats(world.entities, world.facts))
    return out
