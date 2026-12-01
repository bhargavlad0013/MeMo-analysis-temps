"""LLMReasoner (stub for the next phase; no runs in this build).

Design: an API model (configured by `ixmem.config.LLMReasonerConfig`) receives the question and a single
tool, `ask_memory(text: str) -> str`, which forwards a short sub-question to the trained memory through the
same `MemoryClient` the oracle uses. The model may call the tool at most `max_turns` times, then must answer.
Every tool call is recorded in the trace exactly like oracle calls (prompt, raw output, parsed output, step),
so failure attribution and the error model work unchanged.

Rules:
- API keys come only from the env var named in `LLMReasonerConfig.api_key_env`. Never commit keys.
- Sub-questions are free text written by the LLM, so they are NOT guaranteed to use template set B; report
  how often they reuse training phrasings (template set A) as a leakage diagnostic.
- Temperature 0 for determinism; record the model id and API version in metrics.json.
"""

from __future__ import annotations

from typing import Any

from ixmem.config import LLMReasonerConfig
from ixmem.reasoner.base import Trace

ASK_MEMORY_TOOL = {
    "name": "ask_memory",
    "description": "Ask the trained memory model one short factual question. Returns its raw answer text.",
    "input_schema": {
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "One short question, e.g. 'Where was X born?'"}
        },
        "required": ["text"],
    },
}


class LLMReasoner:
    name = "llm"

    def __init__(self, config: LLMReasonerConfig | None = None):
        self.config = config or LLMReasonerConfig()

    def answer(self, question: dict[str, Any], memory: Any, max_turns: int) -> Trace:
        raise NotImplementedError(
            "LLMReasoner is a stub in the foundations build (SPEC.md §4.5, M10). "
            "Implement the ask_memory tool loop described in this module's docstring."
        )

    def answer_batch(self, questions: list[dict[str, Any]], memory: Any, max_turns: int) -> list[Trace]:
        return [self.answer(q, memory, max_turns) for q in questions]
