"""Reasoner and memory interfaces, traces, and plan-step -> query text (template set B)."""

from __future__ import annotations

from typing import Any, Protocol

from ixmem.cards.templates import BACKWARD, FORWARD, fill, qa_prompt
from ixmem.utils.seed import derive_seed
from ixmem.world.compose import KB
from ixmem.world.schema import RELATIONS

Trace = dict[str, Any]
# Trace fields: question_id, type, reasoner, max_turns, calls [{step, prompt, raw, parsed, truncated}],
#               answer (ids), over_budget, n_calls


class MemoryClient(Protocol):
    def ask_batch(self, texts: list[str], max_new_tokens: int) -> list[str]: ...

    def ask(self, text: str, max_new_tokens: int = 16) -> str: ...


class Reasoner(Protocol):
    name: str

    def answer(self, question: dict[str, Any], memory: MemoryClient, max_turns: int) -> Trace: ...

    def answer_batch(
        self, questions: list[dict[str, Any]], memory: MemoryClient, max_turns: int
    ) -> list[Trace]: ...


def step_template_index(question_id: str, step: int, n: int) -> int:
    """Deterministic B-template choice for a plan step."""
    return derive_seed(0, "step-template", question_id, step) % n


def step_query(kb: KB, op: str, relation: str, arg: str, template_index: int) -> str:
    """Query text for a memory step, phrased with template set B (QA form)."""
    if op == "fwd":
        templates = FORWARD[relation]["B_qa"]
        return qa_prompt(fill(templates[template_index % len(templates)], s=kb.name(arg)))
    if op == "bwd":
        templates = BACKWARD[relation]["B_qa"]
        return qa_prompt(fill(templates[template_index % len(templates)], o=kb.name(arg)))
    raise ValueError(op)


def step_answer_type(op: str, relation: str) -> tuple[str, bool]:
    """(expected answer type, is_set) of a memory step."""
    rel = RELATIONS[relation]
    return (rel.object_type, False) if op == "fwd" else (rel.subject_type, True)


class AskCache:
    """Wraps a MemoryClient; identical (prompt, max_new_tokens) queries are answered once (greedy)."""

    def __init__(self, memory: Any):
        self.memory = memory
        self.cache: dict[tuple[str, int], str] = {}
        self.truncated: set[tuple[str, int]] = set()

    def ask_batch(self, texts: list[str], max_new_tokens: int) -> list[str]:
        todo = sorted({t for t in texts if (t, max_new_tokens) not in self.cache})
        if todo:
            outs = self.memory.ask_batch(todo, max_new_tokens)
            flags = getattr(self.memory, "last_truncated", [False] * len(todo))
            for t, o, fl in zip(todo, outs, flags, strict=True):
                self.cache[(t, max_new_tokens)] = o
                if fl:
                    self.truncated.add((t, max_new_tokens))
        return [self.cache[(t, max_new_tokens)] for t in texts]

    def ask(self, text: str, max_new_tokens: int = 16) -> str:
        return self.ask_batch([text], max_new_tokens)[0]

    def was_truncated(self, text: str, max_new_tokens: int) -> bool:
        return (text, max_new_tokens) in self.truncated
