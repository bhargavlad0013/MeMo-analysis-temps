"""KBMemory: a perfect memory that answers B-template single-hop queries straight from the fact table.

It goes through the same text interface as the trained model (query text in, answer text out), so
OracleReasoner + KBMemory = 100% proves that plans, query phrasing, parsing and scoring are right.
"""

from __future__ import annotations

from ixmem.cards.templates import BACKWARD, FORWARD, LIST_SEP, fill, qa_prompt
from ixmem.world.compose import KB
from ixmem.world.schema import RELATIONS


class KBMemory:
    def __init__(self, kb: KB, unknown: str = "unknown"):
        self.unknown = unknown
        self.table: dict[str, str] = {}
        for f in kb.facts:
            for t in FORWARD[f["relation"]]["B_qa"]:
                self._add(qa_prompt(fill(t, s=kb.name(f["subject"]))), kb.name(f["object"]))
        for r, rel in RELATIONS.items():
            if rel.backward:
                for v, subjects in kb.bwd_items(r):
                    for t in BACKWARD[r]["B_qa"]:
                        self._add(
                            qa_prompt(fill(t, o=kb.name(v))), LIST_SEP.join(kb.name(s) for s in subjects)
                        )
        self.calls = 0
        self.last_truncated: list[bool] = []

    def _add(self, prompt: str, answer: str) -> None:
        if prompt in self.table and self.table[prompt] != answer:
            raise ValueError(f"ambiguous query text: {prompt!r}")
        self.table[prompt] = answer

    def ask_batch(self, texts: list[str], max_new_tokens: int) -> list[str]:
        self.calls += len(texts)
        self.last_truncated = [False] * len(texts)
        return [" " + self.table.get(t, self.unknown) for t in texts]

    def ask(self, text: str, max_new_tokens: int = 16) -> str:
        return self.ask_batch([text], max_new_tokens)[0]
