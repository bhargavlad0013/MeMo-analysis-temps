"""Assemble the five training conditions, match budgets, compute coverage, write JSONL + budget.json."""

from __future__ import annotations

import logging
import random
from pathlib import Path
from typing import Any

from ixmem.cards.backward import backward_cards
from ixmem.cards.budget import annotate_tokens, coverage, summarize, total_tokens, within
from ixmem.cards.forward import forward_cards
from ixmem.cards.join import fill_budget, render_join, uniform_order
from ixmem.config import JOIN_KINDS, ResolvedExp
from ixmem.utils.io import read_jsonl, write_json, write_jsonl
from ixmem.utils.seed import derive_seed
from ixmem.utils.tok import get_tokenizer
from ixmem.world.compose import KB, Composition, join_compositions

log = logging.getLogger(__name__)


def tokenizer_slug(name: str) -> str:
    return name.replace("/", "__")


def cards_dir(resolved: ResolvedExp) -> Path:
    d = resolved.world.out_dir / "cards" / tokenizer_slug(resolved.model.tokenizer)
    m = resolved.exp.cards.join_budget_multiplier
    return d if m is None else d / f"m{m:g}"  # v3: one card set per budget multiplier


def cards_path(resolved: ResolvedExp, condition: str, seed: int) -> Path:
    return cards_dir(resolved) / f"{condition}_s{seed}.jsonl"


def budget_path(resolved: ResolvedExp, seed: int) -> Path:
    return cards_dir(resolved) / f"budget_s{seed}.json"


class _JoinRenderer:
    """Renders and token-counts join compositions lazily, caching per composition id."""

    def __init__(self, kb: KB, tok: Any, forms: list[str], per_form: int | None):
        self.kb, self.tok, self.forms, self.per_form = kb, tok, forms, per_form
        self._cache: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def cards(self, comp: Composition, policy: str) -> list[dict[str, Any]]:
        key = (comp.id, policy)
        if key not in self._cache:
            cards = render_join(self.kb, comp, self.forms, policy, self.per_form)
            annotate_tokens(self.tok, cards)
            self._cache[key] = cards
        return self._cache[key]

    def cost(self, comp: Composition) -> int:
        return total_tokens(self.cards(comp, "uniform"))


def build_all(resolved: ResolvedExp, seed: int, conditions: list[str]) -> tuple[dict[str, list[dict]], dict]:
    cc = resolved.exp.cards
    world_dir = resolved.world.out_dir
    test_path = world_dir / "questions" / "test.jsonl"
    if not test_path.is_file():
        raise FileNotFoundError(f"{test_path} missing: run `ixmem questions` first (needed for coverage)")
    kb = KB.load(world_dir)
    tok = get_tokenizer(resolved.model.tokenizer)

    fwd = forward_cards(kb, cc.forms)
    bwd, warnings = backward_cards(kb, cc.forms, cc.max_list_len)
    annotate_tokens(tok, fwd)
    annotate_tokens(tok, bwd)
    b0 = total_tokens(fwd)
    b1 = b0 + total_tokens(bwd)
    m = cc.join_budget_multiplier
    d_b = b1 - b0  # the index's extra cost over F
    join_target = d_b if m is None else int(round(m * d_b))  # F+J and F+J_oracle join tokens
    delta_j = int(round(cc.delta_j_fraction * d_b)) if m is None else int(round((m - 1) * d_b))
    tol = cc.budget_tolerance
    slack = tol / 4  # fill well inside the tolerance

    pool = join_compositions(kb, cc.join_kinds, resolved.world.shared_relations)
    renderer = _JoinRenderer(kb, tok, cc.forms, cc.join_templates_per_form)
    uniform = uniform_order(pool, derive_seed(seed, "joins", "uniform"))

    def uniform_joins(target_join_tokens: int, policy: str = "uniform", skip: set[str] | None = None):
        chosen, _ = fill_budget(uniform, renderer.cost, target_join_tokens, slack, skip_ids=skip)
        return chosen, [c for comp in chosen for c in renderer.cards(comp, policy)]

    test_qs = read_jsonl(test_path)
    out: dict[str, list[dict]] = {}
    info: dict[str, Any] = {"B0": b0, "B1": b1, "delta_j": delta_j, "tolerance": tol, "warnings": warnings,
                            "join_budget_multiplier": m, "join_target": join_target}  # fmt: skip
    for cond in conditions:
        join_ids: set[str] = set()
        if cond == "F":
            cards, target = fwd, b0
        elif cond == "F+B":
            cards, target = fwd + bwd, b1
        elif cond == "F+J":
            if cc.join_policy == "uniform":
                chosen, jc = uniform_joins(join_target)
            else:  # join_policy=oracle turns F+J into a (labelled) oracle condition
                chosen, jc = _oracle_joins(test_qs, pool, renderer, join_target, slack, seed, uniform)
            cards, target = fwd + jc, b0 + join_target
            join_ids = {c.id for c in chosen}
        elif cond == "F+B+J":
            chosen, jc = uniform_joins(delta_j) if delta_j > 0 else ([], [])
            cards, target = fwd + bwd + jc, b1 + delta_j
            join_ids = {c.id for c in chosen}
        elif cond == "F+J_oracle":
            chosen, jc = _oracle_joins(test_qs, pool, renderer, join_target, slack, seed, uniform)
            cards, target = fwd + jc, b0 + join_target
            join_ids = {c.id for c in chosen}
        else:
            raise ValueError(cond)
        summary = summarize(cards)
        if not within(summary["tokens"], target, tol):
            raise RuntimeError(f"{cond}: {summary['tokens']} tokens not within ±{tol:.0%} of target {target}")
        summary |= {
            "target_tokens": target,
            "ratio_to_B1": summary["tokens"] / b1,
            "join_compositions": len(join_ids),
            "coverage": coverage(join_ids, test_qs, JOIN_KINDS),
        }
        info[cond] = summary
        out[cond] = cards
    return out, info


def _oracle_joins(test_qs, pool, renderer, target, slack, seed, uniform):
    """Exactly the test compositions of join-able kinds (labelled upper bound), subsampled if over budget,
    topped up with uniform compositions if under."""
    by_id = {c.id: c for c in pool}
    oracle = sorted(
        {by_id[q["composition_id"]] for q in test_qs if q["composition_id"] in by_id}, key=lambda c: c.id
    )
    random.Random(derive_seed(seed, "joins", "oracle")).shuffle(oracle)
    chosen, total = fill_budget(oracle, renderer.cost, target, slack)
    cards = [c for comp in chosen for c in renderer.cards(comp, "oracle")]
    if total < target * (1 - slack):
        topup, _ = fill_budget(
            uniform, renderer.cost, target, slack, start_total=total, skip_ids={c.id for c in chosen}
        )
        cards += [c for comp in topup for c in renderer.cards(comp, "oracle_topup")]
        chosen = chosen + topup
    return chosen, cards


def build_conditions(resolved: ResolvedExp, seed: int, conditions: list[str]) -> Path:
    out, info = build_all(resolved, seed, conditions)
    for cond, cards in out.items():
        write_jsonl(cards_path(resolved, cond, seed), cards)
    budget = budget_path(resolved, seed)
    if budget.is_file():  # merge with conditions built earlier for this seed
        from ixmem.utils.io import read_json

        old = read_json(budget)
        old.update(info)
        info = old
    write_json(budget, info)
    return cards_dir(resolved)
