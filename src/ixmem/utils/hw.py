"""Hardware inspection: GPU name, VRAM, CUDA version, bf16 support, recommended model config."""

from __future__ import annotations

import platform
from dataclasses import asdict, dataclass


@dataclass
class HwInfo:
    python: str
    platform: str
    torch: str | None
    cuda_available: bool
    cuda_version: str | None
    gpu_name: str | None
    vram_gb: float | None
    compute_capability: str | None
    bf16_supported: bool
    recommended_precision: str
    recommended_model_config: str

    def as_dict(self) -> dict:
        return asdict(self)


def recommend(cuda: bool, vram_gb: float | None, bf16: bool) -> tuple[str, str]:
    """Return (precision, model config path) for the detected hardware."""
    if not cuda or vram_gb is None:
        return "fp32", "configs/model/gpt2_scratch.yaml"
    precision = "bf16" if bf16 else "fp16"
    if vram_gb < 3.0:
        return precision, "configs/model/gpt2_scratch.yaml"
    if vram_gb < 8.0:
        return precision, "configs/model/smollm_135m.yaml"
    if vram_gb < 14.0:
        return precision, "configs/model/smollm_360m_lora.yaml"
    return precision, "configs/model/qwen_05b_lora.yaml"


def inspect_hw() -> HwInfo:
    torch_version = None
    cuda = False
    cuda_version = gpu = cc = None
    vram = None
    bf16 = False
    try:
        import torch

        torch_version = torch.__version__
        cuda = torch.cuda.is_available()
        if cuda:
            props = torch.cuda.get_device_properties(0)
            gpu = props.name
            vram = round(props.total_memory / 1024**3, 2)
            cc = f"{props.major}.{props.minor}"
            cuda_version = torch.version.cuda
            bf16 = bool(torch.cuda.is_bf16_supported()) and props.major >= 8
    except ImportError:  # pragma: no cover
        pass
    precision, model_cfg = recommend(cuda, vram, bf16)
    return HwInfo(
        python=platform.python_version(),
        platform=platform.platform(),
        torch=torch_version,
        cuda_available=cuda,
        cuda_version=cuda_version,
        gpu_name=gpu,
        vram_gb=vram,
        compute_capability=cc,
        bf16_supported=bf16,
        recommended_precision=precision,
        recommended_model_config=model_cfg,
    )


def format_hw(info: HwInfo) -> str:
    lines = [f"{k:26s} {v}" for k, v in info.as_dict().items()]
    return "\n".join(lines)
