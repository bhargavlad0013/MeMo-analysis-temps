"""M1: world determinism, counts, unique names, relation constraints, Zipf shape."""

from __future__ import annotations

from collections import Counter

import pytest

from ixmem.config import load_world_config
from ixmem.utils.io import file_sha256
from ixmem.utils.tok import get_tokenizer, n_tokens
from ixmem.world.generate import generate_and_write, generate_world
from ixmem.world.names import is_blocked
from ixmem.world.schema import BACKWARD_RELATIONS, ENTITY_TYPES, RELATIONS
from ixmem.world.stats import bin_label, list_lengths


@pytest.fixture(scope="module")
def tiny_cfg():
    return load_world_config("configs/world/tiny.yaml")


@pytest.fixture(scope="module")
def tiny(tiny_cfg):
    return generate_world(tiny_cfg)


def test_determinism(tmp_path):
    cfg = load_world_config("configs/world/smoke.yaml")
    a = generate_and_write(cfg.model_copy(update={"data_dir": str(tmp_path / "a")}))
    b = generate_and_write(cfg.model_copy(update={"data_dir": str(tmp_path / "b")}))
    for f in ["entities.jsonl", "facts.jsonl", "stats.json"]:
        assert file_sha256(a / f) == file_sha256(b / f)


def test_different_seed_differs():
    cfg = load_world_config("configs/world/smoke.yaml")
    w0 = generate_world(cfg)
    w1 = generate_world(cfg.model_copy(update={"seed": 1}))
    assert [e["name"] for e in w0.entities] != [e["name"] for e in w1.entities]


def test_counts(tiny, tiny_cfg):
    c = Counter(e["type"] for e in tiny.entities)
    for t in ENTITY_TYPES:
        assert c[t] == getattr(tiny_cfg.counts, t)
    per_rel = Counter(f["relation"] for f in tiny.facts)
    for r, rel in RELATIONS.items():
        assert per_rel[r] == c[rel.subject_type], r


def test_unique_names_and_token_lengths(tiny, tiny_cfg):
    names = [e["name"].lower() for e in tiny.entities]
    assert len(names) == len(set(names))
    tok = get_tokenizer(tiny_cfg.names.tokenizer)
    for e in tiny.entities:
        k = n_tokens(tok, " " + e["name"])
        assert tiny_cfg.names.min_tokens <= k <= tiny_cfg.names.max_tokens, e
        assert not is_blocked(e["name"])
        if e["type"] == "person":
            assert len(e["name"].split()) == 2


def test_relation_constraints(tiny):
    ents = {e["id"]: e for e in tiny.entities}
    mentor = {}
    for f in tiny.facts:
        rel = RELATIONS[f["relation"]]
        assert ents[f["subject"]]["type"] == rel.subject_type
        if rel.object_type == "year":
            assert f["object"].isdigit()
        else:
            assert ents[f["object"]]["type"] == rel.object_type
        if f["relation"] == "mentor":
            mentor[f["subject"]] = f["object"]
    assert all(s != m for s, m in mentor.items()), "self-mentor"
    assert all(mentor[m] != s for s, m in mentor.items()), "2-cycle"
    years = [int(f["object"]) for f in tiny.facts if f["relation"] == "birth_year"]
    assert min(years) >= 1950 and max(years) <= 2005


def test_unique_ids(tiny):
    assert len({f["id"] for f in tiny.facts}) == len(tiny.facts)
    assert len({e["id"] for e in tiny.entities}) == len(tiny.entities)


def test_zipf_shape(tiny):
    """Zipf popularity: a few values hold many subjects; head >> median for every zipf relation."""
    lengths = list_lengths(tiny.facts)
    for r in BACKWARD_RELATIONS:
        counts = sorted(lengths[r].values(), reverse=True)
        median = counts[len(counts) // 2]
        assert counts[0] >= 3 * max(median, 1), (r, counts)
        assert sum(counts[: max(1, len(counts) // 5)]) > 0.4 * sum(counts), (r, counts)


def test_bin_labels():
    assert [bin_label(n) for n in [1, 2, 3, 4, 7, 8, 15, 16, 99]] == [
        "1", "2-3", "2-3", "4-7", "4-7", "8-15", "8-15", "16+", "16+",
    ]  # fmt: skip
