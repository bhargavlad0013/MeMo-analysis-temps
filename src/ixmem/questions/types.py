"""Question types (SPEC.md §4.3): number of forward (a) and backward (b) memory steps per type."""

from __future__ import annotations

from typing import Any

# type -> (a forward steps, b backward steps)
STEP_COUNTS: dict[str, tuple[int, int]] = {
    "fwd1": (1, 0),
    "bwd1": (0, 1),
    "chain2": (2, 0),
    "chain3": (3, 0),
    "intersect": (0, 2),
    "shared": (1, 1),
    "compare": (2, 0),
}

# A question record (JSONL) has these fields:
QUESTION_FIELDS = (
    "id", "type", "split", "composition_id", "question", "prompt", "answer", "answer_text",
    "answer_is_set", "answer_type", "plan", "n_fwd", "n_bwd", "n_calls", "template_index",
)  # fmt: skip

Question = dict[str, Any]
