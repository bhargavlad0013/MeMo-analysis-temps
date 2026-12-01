"""Batched greedy generation behind the MemoryClient interface: text in, answer text out."""

from __future__ import annotations

from typing import Any

import torch


@torch.no_grad()
def generate_batch(
    model: Any, tok: Any, prompts: list[str], max_new_tokens: int, batch_size: int, device: torch.device
) -> tuple[list[str], list[bool]]:
    """Greedy continuation of each prompt; returns (texts cut at the first newline, truncated flags).

    `truncated` = the generation hit max_new_tokens without emitting EOS (e.g. a list too long to fit).
    """
    was_training = model.training
    model.eval()
    eos = tok.eos_token_id
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    outs: list[str] = [""] * len(prompts)
    trunc: list[bool] = [False] * len(prompts)
    for start in range(0, len(order), batch_size):
        idx = order[start : start + batch_size]
        enc = [tok.encode(prompts[i], add_special_tokens=False) for i in idx]
        width = max(len(e) for e in enc)
        input_ids = torch.full((len(enc), width), tok.pad_token_id, dtype=torch.long)
        attn = torch.zeros((len(enc), width), dtype=torch.long)
        for row, e in enumerate(enc):  # left padding
            input_ids[row, width - len(e) :] = torch.tensor(e)
            attn[row, width - len(e) :] = 1
        gen = model.generate(
            input_ids=input_ids.to(device),
            attention_mask=attn.to(device),
            max_new_tokens=max_new_tokens,
            do_sample=False,
            num_beams=1,
            eos_token_id=eos,
            pad_token_id=tok.pad_token_id,
            use_cache=True,
        )
        new = gen[:, width:].tolist()
        for row, i in enumerate(idx):
            toks = new[row]
            hit_eos = eos in toks
            if hit_eos:
                toks = toks[: toks.index(eos)]
            text = tok.decode(toks, skip_special_tokens=True)
            outs[i] = text.split("\n", 1)[0]
            trunc[i] = (not hit_eos) and len(new[row]) >= max_new_tokens and "\n" not in text
    if was_training:
        model.train()
    return outs, trunc


class HFMemory:
    """MemoryClient over a causal LM. Records truncation flags of the last batch."""

    def __init__(self, model: Any, tok: Any, device: torch.device, batch_size: int = 64):
        self.model, self.tok, self.device, self.batch_size = model, tok, device, batch_size
        self.last_truncated: list[bool] = []
        self.calls = 0

    def ask_batch(self, texts: list[str], max_new_tokens: int) -> list[str]:
        self.calls += len(texts)
        outs, self.last_truncated = generate_batch(
            self.model, self.tok, texts, max_new_tokens, self.batch_size, self.device
        )
        return outs

    def ask(self, text: str, max_new_tokens: int = 16) -> str:
        return self.ask_batch([text], max_new_tokens)[0]
