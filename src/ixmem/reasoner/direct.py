"""DirectReasoner: asks the whole question to the memory in one call (the no-reasoner baseline that join
cards are meant to serve)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ixmem.eval.parse import NameIndex, parse_answer
from ixmem.reasoner.base import AskCache, Trace
from ixmem.world.compose import KB


class DirectReasoner:
    name = "direct"

    def __init__(self, kb: KB, max_new_tokens_single: int = 16, max_new_tokens_list: int = 96):
        self.kb = kb
        self.index = NameIndex(kb.entities)
        self.mnt = {False: max_new_tokens_single, True: max_new_tokens_list}

    def answer(self, question: dict[str, Any], memory: Any, max_turns: int) -> Trace:
        return self.answer_batch([question], memory, max_turns)[0]

    def answer_batch(self, questions: list[dict[str, Any]], memory: Any, max_turns: int) -> list[Trace]:
        mem = memory if isinstance(memory, AskCache) else AskCache(memory)
        raws: dict[str, str] = {}
        if max_turns >= 1:
            groups: dict[int, list[dict]] = defaultdict(list)
            for q in questions:
                groups[self.mnt[q["answer_is_set"]]].append(q)
            for mnt, qs in groups.items():
                for q, raw in zip(qs, mem.ask_batch([q["prompt"] for q in qs], mnt), strict=True):
                    raws[q["id"]] = raw
        traces = []
        for q in questions:
            calls, answer = [], []
            if q["id"] in raws:
                raw = raws[q["id"]]
                answer = parse_answer(raw, q["answer_type"], self.index, q["answer_is_set"])
                mnt = self.mnt[q["answer_is_set"]]
                calls = [{"step": 0, "prompt": q["prompt"], "raw": raw, "parsed": answer,
                          "truncated": mem.was_truncated(q["prompt"], mnt)}]  # fmt: skip
            traces.append(
                {
                    "question_id": q["id"],
                    "type": q["type"],
                    "reasoner": self.name,
                    "max_turns": max_turns,
                    "calls": calls,
                    "answer": answer,
                    "over_budget": max_turns < 1,
                    "n_calls": len(calls),
                }
            )
        return traces
