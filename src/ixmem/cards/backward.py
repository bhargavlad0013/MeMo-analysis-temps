"""Backward cards: one per (relation, value) x each A template, listing all subjects in sorted order."""

from __future__ import annotations

import logging
from typing import Any

from ixmem.cards.templates import BACKWARD, LIST_SEP, fill, qa_prompt
from ixmem.world.compose import KB
from ixmem.world.schema import BACKWARD_RELATIONS

log = logging.getLogger(__name__)


def backward_cards(kb: KB, forms: list[str], max_list_len: int) -> tuple[list[dict[str, Any]], list[str]]:
    """Return (cards, warnings). Lists longer than max_list_len are kept whole and reported."""
    cards: list[dict[str, Any]] = []
    warnings: list[str] = []
    for r in BACKWARD_RELATIONS:
        for v, subjects in kb.bwd_items(r):
            names = [kb.name(s) for s in subjects]
            if len(names) > max_list_len:
                msg = f"backward list {r}={v} has {len(names)} subjects (> max_list_len {max_list_len}); kept"
                log.warning(msg)
                warnings.append(msg)
            listed = LIST_SEP.join(names)
            o = kb.name(v)
            fact_ids = list(kb.bwd_fact_ids(r, v))
            for form in forms:
                for i, t in enumerate(BACKWARD[r]["A_stmt" if form == "statement" else "A_qa"]):
                    card = {
                        "id": f"bwd-{r}-{v}-{form}{i}",
                        "kind": "backward",
                        "form": form,
                        "composition_id": f"bwd:{r}:{v}",
                        "source_fact_ids": fact_ids,
                        "answer": listed,
                    }
                    if form == "statement":
                        card |= {"text": fill(t, o=o, l=listed), "prompt": ""}
                    else:
                        prompt = qa_prompt(fill(t, o=o))
                        card |= {"prompt": prompt, "text": f"{prompt} {listed}"}
                    cards.append(card)
    return cards, warnings
