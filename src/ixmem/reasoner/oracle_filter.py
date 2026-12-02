"""FilterReasoner: database-style plans for set questions (evaluation-only; no retraining).

- intersect {s: r1(s)=a, r2(s)=b}: fetch both backward lists, take the SHORTER returned list as candidates,
  and keep each candidate c whose forward lookup r_other(c) equals the other value. A gold member only has to
  appear in one list (the shorter), and forward lookups are reliable; costs 2 + |candidates| memory calls.
- shared (who else has r(s)?): v = r(s); candidates = bwd(r, v) minus s; keep c with r(c) = v (removes extras;
  missing members stay missing); costs 2 + |candidates| calls.
- every other type: the gold plan, exactly as OracleReasoner.
Only memory outputs choose candidates (no gold list lengths are used). Calls beyond max_turns -> "unknown".
"""

from __future__ import annotations

from typing import Any

from ixmem.eval.parse import NameIndex, parse_answer
from ixmem.reasoner.base import AskCache, Trace, step_answer_type, step_query, step_template_index
from ixmem.reasoner.oracle import OracleReasoner
from ixmem.world.compose import KB

FILTER_TYPES = ("intersect", "shared")


class FilterReasoner:
    name = "oracle_filter"

    def __init__(self, kb: KB, max_new_tokens_single: int = 16, max_new_tokens_list: int = 96):
        self.kb = kb
        self.index = NameIndex(kb.entities)
        self.mnt = {False: max_new_tokens_single, True: max_new_tokens_list}
        self.oracle = OracleReasoner(kb, max_new_tokens_single, max_new_tokens_list)

    def answer(self, question: dict[str, Any], memory: Any, max_turns: int) -> Trace:
        return self.answer_batch([question], memory, max_turns)[0]

    def _ask(self, mem: AskCache, queries: list[tuple[dict, str, str, str]]) -> list[list[str]]:
        """(state, op, relation, arg) queries -> parsed outputs, batched by length, logged on the state."""
        out: list[list[str]] = [[] for _ in queries]
        for is_set in (False, True):
            idx = [i for i, (_, op, rel, _) in enumerate(queries) if step_answer_type(op, rel)[1] == is_set]
            if not idx:
                continue
            texts = []
            for i in idx:
                st, op, rel, arg = queries[i]
                ti = step_template_index(st["q"]["id"], len(st["calls"]) + i, 2)
                texts.append(step_query(self.kb, op, rel, arg, ti))
            raws = mem.ask_batch(texts, self.mnt[is_set])
            for i, text, raw in zip(idx, texts, raws, strict=True):
                st, op, rel, _ = queries[i]
                parsed = parse_answer(raw, step_answer_type(op, rel)[0], self.index, is_set)
                out[i] = parsed
                st["calls"].append({"op": op, "relation": rel, "prompt": text, "raw": raw, "parsed": parsed})
        return out

    def answer_batch(self, questions: list[dict[str, Any]], memory: Any, max_turns: int) -> list[Trace]:
        mem = memory if isinstance(memory, AskCache) else AskCache(memory)
        other = [q for q in questions if q["type"] not in FILTER_TYPES]
        by_id = (
            {t["question_id"]: t for t in self.oracle.answer_batch(other, mem, max_turns)} if other else {}
        )
        states = [{"q": q, "calls": [], "cands": [], "keep_rel": None, "keep_val": None}
                  for q in questions if q["type"] in FILTER_TYPES]  # fmt: skip
        inter = [s for s in states if s["q"]["type"] == "intersect"]
        shared = [s for s in states if s["q"]["type"] == "shared"]
        # step 1: both backward lists (intersect); the subject's value (shared)
        q1 = [(s, "bwd", s["q"]["relations"][j], s["q"]["anchors"][j]) for s in inter for j in (0, 1)]
        q1 += [(s, "fwd", s["q"]["relations"][0], s["q"]["anchors"][0]) for s in shared]
        res1 = self._ask(mem, q1)
        for n, s in enumerate(inter):
            l1, l2 = res1[2 * n], res1[2 * n + 1]
            j = 0 if len(l1) <= len(l2) else 1  # shorter RETURNED list
            s["cands"] = [c for c in (l1, l2)[j] if not c.startswith("UNK:")]
            s["keep_rel"], s["keep_val"] = s["q"]["relations"][1 - j], s["q"]["anchors"][1 - j]
        off = 2 * len(inter)
        q2, q2_states = [], []
        for n, s in enumerate(shared):
            v = res1[off + n]
            if len(v) == 1:
                q2.append((s, "bwd", s["q"]["relations"][0], v[0]))
                q2_states.append(s)
                s["keep_rel"], s["keep_val"] = s["q"]["relations"][0], v[0]
        # step 2: the shared value's backward list
        for s, lst in zip(q2_states, self._ask(mem, q2), strict=True):
            s["cands"] = [c for c in lst if c != s["q"]["anchors"][0] and not c.startswith("UNK:")]
        # step 3: verify every candidate with a forward lookup
        q3 = [(s, "fwd", s["keep_rel"], c) for s in states for c in s["cands"]]
        res3 = self._ask(mem, q3)
        kept: dict[int, list[str]] = {}
        for (s, _, _, c), out in zip(q3, res3, strict=True):
            if out == [s["keep_val"]]:
                kept.setdefault(id(s), []).append(c)
        traces = {}
        for s in states:
            q, n_calls = s["q"], len(s["calls"])
            over = n_calls > max_turns
            traces[q["id"]] = {
                "question_id": q["id"], "type": q["type"], "reasoner": self.name, "max_turns": max_turns,
                "calls": s["calls"], "answer": [] if over else sorted(kept.get(id(s), [])),
                "over_budget": over, "n_calls": n_calls,
            }  # fmt: skip
        out = []
        for q in questions:
            t = traces.get(q["id"]) or dict(by_id[q["id"]], reasoner=self.name)
            out.append(t)
        return out
