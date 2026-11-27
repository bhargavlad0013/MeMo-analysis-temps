"""Conditions are matched within ±2% tokens; budget.json is consistent with the card files."""

from __future__ import annotations

import pytest

from ixmem.cards.budget import within
from ixmem.cards.build import budget_path, build_all, cards_path
from ixmem.cards.encode import card_tokens
from ixmem.utils.io import read_json, read_jsonl
from ixmem.utils.tok import get_tokenizer

ALL = ["F", "F+B", "F+J", "F+B+J", "F+J_oracle"]


@pytest.mark.parametrize("env_name", ["smoke_env", "tiny_env"])
def test_matched_budgets(env_name, request):
    env = request.getfixturevalue(env_name)
    b = read_json(budget_path(env, 0))
    tol = b["tolerance"]
    assert b["F"]["tokens"] == b["B0"]
    assert b["F+B"]["tokens"] == b["B1"]
    assert within(b["F+J"]["tokens"], b["B1"], tol)
    assert within(b["F+J_oracle"]["tokens"], b["B1"], tol)
    assert within(b["F+B+J"]["tokens"], b["B1"] + b["delta_j"], tol)
    for cond in ALL:
        assert b[cond]["generator_calls"] == 0
        assert "coverage" in b[cond]


def test_budget_json_matches_files(smoke_env):
    tok = get_tokenizer(smoke_env.model.tokenizer)
    b = read_json(budget_path(smoke_env, 0))
    for cond in ALL:
        cards = read_jsonl(cards_path(smoke_env, cond, 0))
        assert len(cards) == b[cond]["cards"]
        assert sum(c["n_tokens"] for c in cards) == b[cond]["tokens"]
        for c in cards[:50]:
            assert c["n_tokens"] == card_tokens(tok, c)


def test_coverage(tiny_env):
    b = read_json(budget_path(tiny_env, 0))
    assert b["F"]["coverage"]["overall"] == 0.0
    # oracle joins cover far more test compositions than uniform ones
    assert b["F+J_oracle"]["coverage"]["joinable"] > b["F+J"]["coverage"]["joinable"]
    assert b["F+J_oracle"]["coverage"]["by_type"]["compare"] == 0.0


def test_deterministic(tiny_env):
    def ids(seed):
        out, _ = build_all(tiny_env, seed, ["F+J"])
        return [k["id"] for k in out["F+J"]]

    assert ids(0) == ids(0)
    assert ids(0) != ids(1)
