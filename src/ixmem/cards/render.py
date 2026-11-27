"""Render a Composition with template set A (cards) or B (questions/queries).

Used by `cards/join.py` (side A) and by `questions` (side B). Imports only templates and world.
"""

from __future__ import annotations

from ixmem.cards.templates import (
    BACKWARD,
    COMPARE,
    CONDITIONS,
    FORWARD,
    INTERSECT,
    LIST_SEP,
    ROLE_PHRASES,
    SHARED,
    fill,
    qa_prompt,
)
from ixmem.world.compose import KB, Composition

FORM_KEY = {"statement": "stmt", "qa": "qa"}


def answer_text(kb: KB, comp: Composition) -> str:
    return LIST_SEP.join(kb.name(x) for x in comp.answer)


def outer_templates(comp: Composition, side: str, form: str) -> list[str]:
    key = f"{side}_{FORM_KEY[form]}"
    if comp.kind in ("fwd1", "chain2", "chain3"):
        return FORWARD[comp.relations[-1]][key]
    if comp.kind == "bwd1":
        return BACKWARD[comp.relations[0]][key]
    if comp.kind == "intersect":
        return INTERSECT[key]
    if comp.kind == "shared":
        return SHARED[comp.relations[0]][key]
    if comp.kind == "compare":
        return COMPARE[comp.relations[0]].get(key, [])
    raise ValueError(f"unknown composition kind {comp.kind}")


def subject_phrase(kb: KB, comp: Composition, side: str, i: int) -> str:
    """Name of the anchor wrapped in role phrases for every hop except the last (chains)."""
    x = kb.name(comp.anchors[0])
    if comp.kind.startswith("chain"):
        for r in comp.relations[:-1]:
            phrases = ROLE_PHRASES[r][side]
            x = phrases[i % len(phrases)].format(s=x)
    return x


def slots(
    kb: KB, comp: Composition, side: str, i: int, anchors: tuple[str, ...] | None = None
) -> dict[str, str]:
    """Template slot values for template index i. `anchors` overrides the order (compare questions)."""
    anchors = anchors or comp.anchors
    if comp.kind in ("fwd1", "chain2", "chain3", "shared"):
        out = {"s": subject_phrase(kb, comp, side, i)}
    elif comp.kind == "bwd1":
        out = {"o": kb.name(anchors[0])}
    elif comp.kind == "intersect":
        (r1, r2), (a, b) = comp.relations, anchors
        c1 = CONDITIONS[r1][side][i % len(CONDITIONS[r1][side])].format(o=kb.name(a))
        c2 = CONDITIONS[r2][side][i % len(CONDITIONS[r2][side])].format(o=kb.name(b))
        out = {"c1": c1, "c2": c2}
    elif comp.kind == "compare":
        out = {"a": kb.name(anchors[0]), "b": kb.name(anchors[1])}
    else:
        raise ValueError(comp.kind)
    ans = answer_text(kb, comp)
    out["l"] = ans
    out.setdefault("o", ans)  # backward questions keep {o} = the queried value
    return out


def render(
    kb: KB, comp: Composition, side: str, form: str, i: int, anchors: tuple[str, ...] | None = None
) -> dict[str, str]:
    """Return {'text', 'prompt', 'answer', 'question'} for template i of (side, form)."""
    t = outer_templates(comp, side, form)[i]
    s = slots(kb, comp, side, i, anchors)
    ans = s["l"]
    if form == "statement":
        return {"text": fill(t, **s), "prompt": "", "answer": ans, "question": ""}
    question = fill(t, **s)  # QA templates hold only the question; unused slots are ignored
    prompt = qa_prompt(question)
    return {"text": f"{prompt} {ans}", "prompt": prompt, "answer": ans, "question": question}
