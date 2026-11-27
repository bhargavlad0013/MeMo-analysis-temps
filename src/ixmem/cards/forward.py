"""Forward cards: one per fact x each A template (statement and QA forms)."""

from __future__ import annotations

from typing import Any

from ixmem.cards.templates import FORWARD, fill, qa_prompt
from ixmem.world.compose import KB


def forward_cards(kb: KB, forms: list[str]) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for f in kb.facts:
        r, s, o = f["relation"], kb.name(f["subject"]), kb.name(f["object"])
        comp = f"fwd:{r}:{f['subject']}"
        for form in forms:
            for i, t in enumerate(FORWARD[r]["A_stmt" if form == "statement" else "A_qa"]):
                card = {
                    "id": f"fwd-{f['id']}-{form}{i}",
                    "kind": "forward",
                    "form": form,
                    "composition_id": comp,
                    "source_fact_ids": [f["id"]],
                    "answer": o,
                }
                if form == "statement":
                    card |= {"text": fill(t, s=s, o=o), "prompt": ""}
                else:
                    prompt = qa_prompt(fill(t, s=s))
                    card |= {"prompt": prompt, "text": f"{prompt} {o}"}
                cards.append(card)
    return cards
