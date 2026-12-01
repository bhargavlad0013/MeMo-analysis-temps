"""OracleReasoner: executes each question's gold plan by querying the memory (SPEC.md §4.5).

Memory steps become B-template queries; set operations run in Python on parsed lists. If a plan needs more
memory calls than max_turns, the answer is "unknown" (scored wrong). Batched: all questions advance one
plan step at a time so every step's queries go to the memory in one batch.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ixmem.eval.parse import NameIndex, parse_answer
from ixmem.questions.plans import MEMORY_OPS, apply_set_op, resolve
from ixmem.reasoner.base import AskCache, Trace, step_answer_type, step_query, step_template_index
from ixmem.world.compose import KB


class OracleReasoner:
    name = "oracle"

    def __init__(self, kb: KB, max_new_tokens_single: int = 16, max_new_tokens_list: int = 96):
        self.kb = kb
        self.index = NameIndex(kb.entities)
        self.mnt = {False: max_new_tokens_single, True: max_new_tokens_list}

    def answer(self, question: dict[str, Any], memory: Any, max_turns: int) -> Trace:
        return self.answer_batch([question], memory, max_turns)[0]

    def answer_batch(self, questions: list[dict[str, Any]], memory: Any, max_turns: int) -> list[Trace]:
        mem = memory if isinstance(memory, AskCache) else AskCache(memory)
        states = [{"q": q, "outputs": [], "calls": [], "over": q["n_calls"] > max_turns} for q in questions]
        max_len = max((len(q["plan"]) for q in questions), default=0)
        for k in range(max_len):
            pending: dict[int, list[tuple[dict, int, str, str, bool]]] = defaultdict(list)
            for st in states:
                plan = st["q"]["plan"]
                if st["over"] or k >= len(plan):
                    continue
                step = plan[k]
                if step["op"] not in MEMORY_OPS:
                    st["outputs"].append(apply_set_op(step, st["outputs"]))
                    continue
                arg = resolve(step["subject"] if step["op"] == "fwd" else step["value"], st["outputs"])
                if arg is None:  # upstream step failed to give exactly one item
                    st["outputs"].append([])
                    st["calls"].append(
                        {"step": k, "prompt": None, "raw": None, "parsed": [], "skipped": True}
                    )
                    continue
                atype, is_set = step_answer_type(step["op"], step["relation"])
                ti = step_template_index(st["q"]["id"], k, 2)
                text = step_query(self.kb, step["op"], step["relation"], arg, ti)
                pending[self.mnt[is_set]].append((st, k, text, atype, is_set))
            for mnt, items in pending.items():
                raws = mem.ask_batch([it[2] for it in items], mnt)
                for (st, k, text, atype, is_set), raw in zip(items, raws, strict=True):
                    parsed = parse_answer(raw, atype, self.index, is_set)
                    st["outputs"].append(parsed)
                    st["calls"].append(
                        {"step": k, "prompt": text, "raw": raw, "parsed": parsed,
                         "truncated": mem.was_truncated(text, mnt)}
                    )  # fmt: skip
        traces = []
        for st in states:
            q = st["q"]
            answer = [] if st["over"] else (st["outputs"][-1] if st["outputs"] else [])
            traces.append(
                {
                    "question_id": q["id"],
                    "type": q["type"],
                    "reasoner": self.name,
                    "max_turns": max_turns,
                    "calls": st["calls"],
                    "step_outputs": st["outputs"],
                    "answer": answer,
                    "over_budget": st["over"],
                    "n_calls": sum(1 for c in st["calls"] if not c.get("skipped")),
                }
            )
        return traces
