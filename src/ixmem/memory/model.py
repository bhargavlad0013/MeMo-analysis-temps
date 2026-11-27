"""Load, save and reload memory models: HF pretrained (optionally + LoRA) or a tiny GPT-2 from scratch."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch

from ixmem.config import ModelConfig
from ixmem.utils.io import read_json, write_json
from ixmem.utils.tok import get_tokenizer

DTYPES = {"fp32": torch.float32, "fp16": torch.float16, "bf16": torch.bfloat16}


def resolve_device(pref: str) -> torch.device:
    if pref == "cuda" or (pref == "auto" and torch.cuda.is_available()):
        return torch.device("cuda")
    return torch.device("cpu")


def resolve_precision(pref: str, device: torch.device) -> str:
    """auto -> bf16 if the GPU supports it, else fp16 (with GradScaler); fp32 on CPU."""
    if device.type != "cuda":
        return "fp32"
    if pref != "auto":
        return pref
    major = torch.cuda.get_device_properties(device).major
    return "bf16" if (torch.cuda.is_bf16_supported() and major >= 8) else "fp16"


def build_model(mcfg: ModelConfig, seed: int) -> Any:
    """Fresh model for training, fp32 master weights."""
    from transformers import AutoModelForCausalLM, GPT2Config, GPT2LMHeadModel

    tok = get_tokenizer(mcfg.tokenizer)
    torch.manual_seed(seed)
    if mcfg.kind == "gpt2_scratch":
        sc = mcfg.scratch
        assert sc is not None
        cfg = GPT2Config(
            vocab_size=len(tok),
            n_positions=sc.n_positions,
            n_embd=sc.n_embd,
            n_layer=sc.n_layer,
            n_head=sc.n_head,
            bos_token_id=tok.eos_token_id,
            eos_token_id=tok.eos_token_id,
            pad_token_id=tok.pad_token_id,
        )
        model = GPT2LMHeadModel(cfg)
    else:
        model = AutoModelForCausalLM.from_pretrained(mcfg.hf_id, dtype=torch.float32)
    if mcfg.lora is not None:
        from peft import LoraConfig as PeftLora
        from peft import get_peft_model

        lc = mcfg.lora
        model = get_peft_model(
            model,
            PeftLora(
                r=lc.r,
                lora_alpha=lc.alpha,
                lora_dropout=lc.dropout,
                target_modules=lc.target_modules,
                task_type="CAUSAL_LM",
            ),
        )
    if mcfg.train.gradient_checkpointing:
        enable = (
            getattr(model, "activation_checkpointing_enable", None) or model.gradient_checkpointing_enable
        )
        enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        if mcfg.lora is not None:
            model.enable_input_require_grads()
    model.config.use_cache = False
    return model


def backbone_and_head(model: Any) -> tuple[Any, Any]:
    """(transformer body returning hidden states, lm_head) for HF causal LMs, with or without peft."""
    inner = model.get_base_model() if hasattr(model, "get_base_model") else model
    return getattr(inner, inner.base_model_prefix), inner.get_output_embeddings()


def trainable_state(model: Any, dtype: torch.dtype) -> dict[str, torch.Tensor]:
    """CPU copy of trainable parameters (all params for full fine-tune, adapters for LoRA)."""
    return {
        n: p.detach().to("cpu", dtype=dtype, copy=True)
        for n, p in model.named_parameters()
        if p.requires_grad
    }


def load_trainable_state(model: Any, state: dict[str, torch.Tensor]) -> None:
    params = dict(model.named_parameters())
    with torch.no_grad():
        for n, v in state.items():
            params[n].copy_(v.to(params[n].device, dtype=params[n].dtype))


def save_checkpoint(model: Any, path: Path, mcfg: ModelConfig, save_dtype: str, meta: dict) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if mcfg.lora is None:
        model.to(DTYPES[save_dtype])
    model.save_pretrained(str(path), safe_serialization=True)
    write_json(path / "ixmem_meta.json", meta | {"save_dtype": save_dtype, "lora": mcfg.lora is not None})


def load_checkpoint(path: Path, mcfg: ModelConfig, device: torch.device, dtype: torch.dtype) -> Any:
    """Load a saved checkpoint for inference."""
    from transformers import AutoModelForCausalLM

    if (path / "final.json").is_file():  # pointer to the best checkpoint
        path = path.parent / read_json(path / "final.json")["same_as"]
    meta = read_json(path / "ixmem_meta.json")
    if meta.get("lora"):
        from peft import PeftModel

        base = AutoModelForCausalLM.from_pretrained(mcfg.hf_id, dtype=dtype)
        model = PeftModel.from_pretrained(base, str(path)).merge_and_unload()
    else:
        model = AutoModelForCausalLM.from_pretrained(str(path), dtype=dtype)
    model.to(device).eval()
    model.config.use_cache = True
    return model
