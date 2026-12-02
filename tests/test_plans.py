"""OracleReasoner + KBMemory = 100% on every question type (proves plans, phrasing, parsing, scoring)."""

from __future__ import annotations

import pytest

from ixmem.eval.score import score
from ixmem.memory.kb_memory import KBMemory
from ixmem.questions.plans import execute
from ixmem.questions.types import STEP_COUNTS
from ixmem.reasoner.direct import DirectReasoner
from ixmem.reasoner.oracle import OracleReasoner
from ixmem.utils.io import read_jsonl
from ixmem.world.compose import KB


def _qs(env, split="test"):
    return read_jsonl(env.world.out_dir / "questions" / f"{split}.jsonl")


@pytest.mark.parametrize("env_name", ["smoke_env", "tiny_env"])
@pytest.mark.parametrize("split", ["dev", "test"])
def test_oracle_kb_memory_is_perfect(env_name, split, request):
    env = request.getfixturevalue(env_name)
    kb = KB.load(env.world.out_dir)
    qs = _qs(env, split)
    traces = OracleReasoner(kb).answer_batch(qs, KBMemory(kb), max_turns=4)
    by_type: dict[str, list[bool]] = {}
    for q, t in zip(qs, traces, strict=True):
        by_type.setdefault(q["type"], []).append(
            score(t["answer"], q["answer"], q["answer_is_set"])["correct"]
        )
    if split == "test":
        assert set(by_type) == set(STEP_COUNTS)
    for qtype, results in by_type.items():
        assert all(results), f"{qtype}: {sum(results)}/{len(results)}"


def test_question_metadata(tiny_env):
    qs = _qs(tiny_env)
    for q in qs:
        a, b = STEP_COUNTS[q["type"]]
        assert (q["n_fwd"], q["n_bwd"]) == (a, b)
        assert q["n_calls"] == a + b
        assert q["answer"], q["id"]
        assert q["prompt"] == f"Q: {q['question']} A:"
    sizes = [len(q["answer"]) for q in qs if q["type"] == "intersect"]
    assert sum(1 <= s <= 3 for s in sizes) / len(sizes) > 0.9


def test_plan_execution_on_kb(tiny_env):
    kb = KB.load(tiny_env.world.out_dir)

    def step(op, rel, arg):
        if op == "fwd":
            v = kb.fwd(arg, rel)
            return [v] if v else []
        return list(kb.bwd(rel, arg))

    for q in _qs(tiny_env):
        out = execute(q["plan"], step)
        assert sorted(out[-1]) == sorted(q["answer"]), q["id"]


def test_turn_budget(smoke_env):
    kb = KB.load(smoke_env.world.out_dir)
    qs = {q["id"]: q for q in _qs(smoke_env)}
    for t in OracleReasoner(kb).answer_batch(list(qs.values()), KBMemory(kb), max_turns=1):
        q = qs[t["question_id"]]
        assert t["over_budget"] == (q["n_calls"] > 1)
        if t["over_budget"]:
            assert t["answer"] == [] and t["n_calls"] == 0


def test_direct_reasoner_one_call(smoke_env):
    kb = KB.load(smoke_env.world.out_dir)
    qs = _qs(smoke_env)
    traces = DirectReasoner(kb).answer_batch(qs, KBMemory(kb), max_turns=4)
    assert all(t["n_calls"] == 1 for t in traces)
    # KBMemory only knows single-hop B queries: direct fwd1 questions are answered exactly.
    for q, t in zip(qs, traces, strict=True):
        if q["type"] == "fwd1":
            assert score(t["answer"], q["answer"], False)["correct"]


@pytest.mark.parametrize("env_name", ["smoke_env", "tiny_env"])
def test_filter_reasoner_kb_memory_is_perfect(env_name, request):
    from ixmem.reasoner.oracle_filter import FilterReasoner

    env = request.getfixturevalue(env_name)
    kb = KB.load(env.world.out_dir)
    qs = _qs(env)
    traces = FilterReasoner(kb).answer_batch(qs, KBMemory(kb), max_turns=10_000)
    for q, t in zip(qs, traces, strict=True):
        assert score(t["answer"], q["answer"], q["answer_is_set"])["correct"], (
            q["id"],
            t["answer"],
            q["answer"],
        )
        if q["type"] == "intersect":
            assert t["n_calls"] == 2 + min(len(kb.bwd(q["relations"][j], q["anchors"][j])) for j in (0, 1))
