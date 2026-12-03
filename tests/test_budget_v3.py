"""v3 budget multiplier: F+J / F+J_oracle get m * dB join tokens; F+B+J gets dB of backward + (m - 1) * dB of
joins, so all three have the same total; v1/v2 run ids and card paths are unchanged when m is unset."""

from __future__ import annotations

from ixmem.cards.budget import within
from ixmem.cards.build import build_all, cards_dir
from ixmem.config import load_exp_config
from ixmem.utils.runs import make_run_id


def _with_m(env, m):
    cards = env.exp.cards.model_copy(update={"join_budget_multiplier": m})
    return env.model_copy(update={"exp": env.exp.model_copy(update={"cards": cards})})


def test_multiplier_two_matches_totals(tiny_env):
    env = _with_m(tiny_env, 2.0)
    _, info = build_all(env, 0, ["F", "F+B", "F+J", "F+J_oracle", "F+B+J"])
    b0, b1, tol = info["B0"], info["B1"], info["tolerance"]
    total = b0 + 2 * (b1 - b0)
    for cond in ("F+J", "F+J_oracle", "F+B+J"):
        assert within(info[cond]["tokens"], total, tol), cond
    assert info["F+B+J"]["by_kind"]["backward"]["tokens"] == b1 - b0
    assert info["join_budget_multiplier"] == 2.0
    # more join budget covers at least as much
    _, info1 = build_all(_with_m(tiny_env, 1.0), 0, ["F+J"])
    assert info["F+J"]["coverage"]["joinable"] >= info1["F+J"]["coverage"]["joinable"]


def test_multiplier_one_fbj_is_fb(tiny_env):
    _, info = build_all(_with_m(tiny_env, 1.0), 0, ["F+B", "F+B+J"])
    assert info["F+B+J"]["tokens"] == info["F+B"]["tokens"]


def test_v2_ids_and_paths_unchanged():
    r = load_exp_config("configs/exp/killtest2.yaml")
    assert make_run_id(r, "F+B", 0) == "killtest2_F+B_smollm135m_s0_b3041e53"
    assert cards_dir(r).name != "m1"
    assert cards_dir(_with_m(r, 2.0)).name == "m2"
