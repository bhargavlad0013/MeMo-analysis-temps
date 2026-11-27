"""Tokenizer loading and token counting, cached per tokenizer name."""

from __future__ import annotations

from functools import lru_cache
from typing import Any


@lru_cache(maxsize=4)
def get_tokenizer(name: str) -> Any:
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(name)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    return tok


def n_tokens(tok: Any, text: str) -> int:
    return len(tok.encode(text, add_special_tokens=False))
