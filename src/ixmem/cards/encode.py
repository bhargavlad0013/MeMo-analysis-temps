"""Card -> token ids and loss mask. The single source of truth for both budgets and training.

QA cards: prompt "Q: ... A:" and answer " <answer><eos>" are tokenized separately, exactly as at inference
(the prompt is tokenized alone, then the model generates). Loss on answer tokens only.
Statement cards: "<text><eos>", loss on all tokens (or only on the answer span if configured).
"""

from __future__ import annotations

from typing import Any


def encode_card(
    tok: Any, card: dict[str, Any], loss_on_statement_all: bool = True
) -> tuple[list[int], list[int]]:
    eos = tok.eos_token_id
    if card["form"] == "qa":
        p = tok.encode(card["prompt"], add_special_tokens=False)
        a = tok.encode(" " + card["answer"], add_special_tokens=False) + [eos]
        return p + a, [0] * len(p) + [1] * len(a)
    text = card["text"]
    if loss_on_statement_all:
        ids = tok.encode(text, add_special_tokens=False) + [eos]
        return ids, [1] * len(ids)
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    start = text.rfind(card["answer"])
    end = start + len(card["answer"])
    mask = [1 if (start >= 0 and s < end and e > start) else 0 for s, e in enc["offset_mapping"]]
    return list(enc["input_ids"]) + [eos], mask + [1]


def card_tokens(tok: Any, card: dict[str, Any]) -> int:
    return len(encode_card(tok, card)[0])
