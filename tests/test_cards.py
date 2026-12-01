"""Forward/backward card counts, backward lists complete and sorted, join cards valid."""

from __future__ import annotations

from collections import Counter

from ixmem.cards.build import cards_path
from ixmem.cards.templates import BACKWARD, FORWARD, LIST_SEP
from ixmem.utils.io import read_jsonl
from ixmem.world.compose import KB, join_compositions
from ixmem.world.schema import BACKWARD_RELATIONS


def _cards(env, cond):
    return read_jsonl(cards_path(env, cond, 0))


def test_forward_counts(smoke_env):
    kb = KB.load(smoke_env.world.out_dir)
    fwd = [c for c in _cards(smoke_env, "F") if c["kind"] == "forward"]
    expected = sum(
        len(FORWARD[f["relation"]]["A_stmt"]) + len(FORWARD[f["relation"]]["A_qa"]) for f in kb.facts
    )
    assert len(fwd) == expected
    assert len({c["id"] for c in fwd}) == len(fwd)


def test_backward_counts_complete_sorted(smoke_env):
    kb = KB.load(smoke_env.world.out_dir)
    bwd = [c for c in _cards(smoke_env, "F+B") if c["kind"] == "backward"]
    per_rel = {r: len(BACKWARD[r]["A_stmt"]) + len(BACKWARD[r]["A_qa"]) for r in BACKWARD_RELATIONS}
    assert len(bwd) == sum(per_rel[r] * len(kb.bwd_items(r)) for r in BACKWARD_RELATIONS)
    assert bwd
    for c in bwd:
        _, r, v = c["composition_id"].split(":")
        gold = [kb.name(s) for s in kb.bwd(r, v)]
        names = c["answer"].split(LIST_SEP)
        assert names == gold, c["id"]  # complete and in the fixed (sorted) order
        assert names == sorted(names, key=lambda n: (n.lower(), n))
        assert c["answer"] in c["text"]


def test_join_cards_valid(smoke_env):
    kb = KB.load(smoke_env.world.out_dir)
    kinds, shared = smoke_env.exp.cards.join_kinds, smoke_env.world.shared_relations
    valid = {c.id: c for c in join_compositions(kb, kinds, shared)}
    joins = [c for c in _cards(smoke_env, "F+J") if c["kind"] == "join"]
    assert joins
    per_comp = Counter(c["composition_id"] for c in joins)
    for c in joins:
        comp = valid[c["composition_id"]]  # every join composition exists in the world
        assert c["answer"] == LIST_SEP.join(kb.name(x) for x in comp.answer)
        assert c["answer"] in c["text"]
    assert len(set(per_comp.values())) == 1  # every composition rendered with every A template


def test_qa_cards_have_prompt_prefix(smoke_env):
    for c in _cards(smoke_env, "F+B+J"):
        if c["form"] == "qa":
            assert c["text"] == f"{c['prompt']} {c['answer']}"
            assert c["prompt"].startswith("Q: ") and c["prompt"].endswith(" A:")
