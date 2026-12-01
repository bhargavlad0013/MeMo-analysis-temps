"""Join cards (chain, intersection, and shared = chain with a backward second hop).

LEAKAGE RULE 3 (SPEC.md §4.6): this module must never import `ixmem.questions` and never read question
files. Under the `uniform` policy compositions are sampled from the world's composition space only.
The `oracle` policy receives an explicit list of compositions from the caller (`cards/build.py`).
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable
from typing import Any

from ixmem.cards.render import outer_templates, render
from ixmem.utils.seed import derive_seed
from ixmem.world.compose import KB, Composition


def template_indices(comp_id: str, form: str, n: int, per_form: int | None) -> list[int]:
    """All n templates, or `per_form` of them starting at a deterministic per-composition offset."""
    if per_form is None or per_form >= n:
        return list(range(n))
    off = derive_seed(0, "join-template", comp_id, form) % n
    return [(off + j) % n for j in range(per_form)]


def render_join(
    kb: KB, comp: Composition, forms: list[str], policy: str, per_form: int | None = None
) -> list[dict[str, Any]]:
    """A-template cards for one composition (all templates by default: same exposure as forward cards)."""
    cards = []
    for form in forms:
        for i in template_indices(comp.id, form, len(outer_templates(comp, "A", form)), per_form):
            r = render(kb, comp, "A", form, i)
            cards.append(
                {
                    "id": f"join-{comp.id}-{form}{i}",
                    "kind": "join",
                    "join_kind": comp.kind,
                    "policy": policy,
                    "form": form,
                    "composition_id": comp.id,
                    "source_fact_ids": list(comp.source_fact_ids),
                    "text": r["text"],
                    "prompt": r["prompt"],
                    "answer": r["answer"],
                }
            )
    return cards


def uniform_order(pool: list[Composition], seed: int) -> list[Composition]:
    """Seeded uniform shuffle of every valid composition (the pool is world-derived only)."""
    order = list(pool)
    random.Random(seed).shuffle(order)
    return order


def fill_budget(
    comps: Iterable[Composition],
    cost: Callable[[Composition], int],
    target: int,
    slack: float,
    start_total: int = 0,
    skip_ids: set[str] | None = None,
) -> tuple[list[Composition], int]:
    """Greedily take compositions in order until `target` tokens (within ±slack·target) are filled.

    Compositions that would overshoot target·(1+slack) are skipped; stops once total ≥ target·(1−slack).
    """
    chosen: list[Composition] = []
    total = start_total
    lo, hi = target * (1 - slack), target * (1 + slack)
    skip_ids = skip_ids or set()
    for c in comps:
        if total >= lo:
            break
        if c.id in skip_ids:
            continue
        k = cost(c)
        if total + k <= hi:
            chosen.append(c)
            total += k
    return chosen, total
