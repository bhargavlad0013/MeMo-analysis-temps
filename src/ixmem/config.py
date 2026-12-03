"""Pydantic models for every YAML config. No magic constants elsewhere: knobs live here."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

CONDITIONS = ("F", "F+B", "F+J", "F+B+J", "F+J_oracle")
QUESTION_TYPES = ("fwd1", "bwd1", "chain2", "chain3", "intersect", "shared", "compare")
JOIN_KINDS = ("chain2", "chain3", "intersect", "shared")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- world


class EntityCounts(_Strict):
    person: int = 300
    city: int = 40
    company: int = 30
    university: int = 15
    instrument: int = 12
    country: int = 8


class NamesConfig(_Strict):
    tokenizer: str = "HuggingFaceTB/SmolLM2-135M"
    min_tokens: int = 2  # full name, counted with a leading space as it appears mid-sentence
    max_tokens: int = 3
    syllables_min: int = 1
    syllables_max: int = 3
    max_attempts: int = 200_000


class QuestionsConfig(_Strict):
    n_test_per_type: int = 200
    n_dev_per_type: int = 50
    types: list[str] = Field(default_factory=lambda: list(QUESTION_TYPES))
    intersect_preferred_max: int = 3  # prefer answer sets of size 1..this
    compare_relation: str = "birth_year"


class WorldConfig(_Strict):
    name: str
    seed: int = 0
    counts: EntityCounts = Field(default_factory=EntityCounts)
    zipf_s: float = 1.1
    birth_year_range: tuple[int, int] = (1950, 2005)
    founded_year_range: tuple[int, int] = (1850, 2020)
    # composition space for "shared" questions/joins; world-level so joins never read question config
    shared_relations: list[str] = Field(default_factory=lambda: ["works_at"])
    names: NamesConfig = Field(default_factory=NamesConfig)
    questions: QuestionsConfig = Field(default_factory=QuestionsConfig)
    data_dir: str = "data"

    @property
    def out_dir(self) -> Path:
        return Path(self.data_dir) / self.name


# ---------------------------------------------------------------- cards


class CardsConfig(_Strict):
    forms: list[Literal["statement", "qa"]] = Field(default_factory=lambda: ["statement", "qa"])
    max_list_len: int = 40  # longer backward lists are kept whole but logged
    join_policy: Literal["uniform", "oracle"] = "uniform"
    join_kinds: list[str] = Field(default_factory=lambda: list(JOIN_KINDS))
    budget_tolerance: float = 0.02
    delta_j_fraction: float = 1.0  # F+B+J gets B1 + delta_j_fraction * (B1 - B0) tokens
    # A templates per join composition and form (None = all, same exposure as forward). See decisions.md
    join_templates_per_form: int | None = 1
    # v3: join tokens = m * dB (dB = backward-card tokens). F+J and F+J_oracle get m * dB of joins; F+B+J
    # gets full backward cards plus (m - 1) * dB of uniform joins, so all three have the same total at m.
    # None = the v1/v2 rule (F+J: dB, F+B+J: delta_j_fraction * dB).
    join_budget_multiplier: float | None = None


# ---------------------------------------------------------------- model


class LoraConfig(_Strict):
    r: int = 16
    alpha: int = 32
    dropout: float = 0.05
    target_modules: list[str] = Field(
        default_factory=lambda: ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    )


class ScratchGPT2(_Strict):
    n_layer: int = 4
    n_embd: int = 256
    n_head: int = 4
    n_positions: int = 1024


class TrainConfig(_Strict):
    seq_len: int = 96  # nominal length: micro-batch token cap = micro_batch * seq_len
    max_seq_len: int = 1024  # hard truncation (logged); long backward lists stay whole below this
    micro_batch: int = 16
    grad_accum: int = 4
    precision: Literal["auto", "fp32", "fp16", "bf16"] = "auto"
    gradient_checkpointing: bool = True
    lr: float = 3e-4
    warmup_frac: float = 0.03
    weight_decay: float = 0.01
    max_grad_norm: float = 1.0
    max_epochs: int = 60
    early_stop_target: float = 0.95
    plateau_patience: int = 5
    plateau_min_delta: float = 0.005
    loss_on_statement_all: bool = True
    probe_n_facts: int = 256
    probe_batch_size: int = 64
    device: Literal["auto", "cpu", "cuda"] = "auto"
    save_dtype: Literal["fp32", "fp16", "bf16"] = "fp16"
    fixed_epochs: int | None = None  # train exactly N epochs, no early stopping, last epoch kept (controls)
    sort_window: int = 512  # cards sorted by length inside windows of this size, then batches shuffled
    min_micro_batch: int = 1
    # early-stopping probe: "forward" = train-phrasing forward facts only (kill test v1);
    # "all_kinds" = every card kind the condition trains on (forward, backward, join), each must reach target
    stop_probe: Literal["forward", "all_kinds"] = "forward"
    probe_n_per_kind: int = 192
    probe_max_new_tokens_list: int = 96


class ModelConfig(_Strict):
    name: str  # slug used in run ids
    kind: Literal["hf", "gpt2_scratch"] = "hf"
    hf_id: str | None = None
    tokenizer: str = "HuggingFaceTB/SmolLM2-135M"
    lora: LoraConfig | None = None
    scratch: ScratchGPT2 | None = None
    train: TrainConfig = Field(default_factory=TrainConfig)

    @model_validator(mode="after")
    def _check(self) -> ModelConfig:
        if self.kind == "hf" and not self.hf_id:
            raise ValueError("kind=hf needs hf_id")
        if self.kind == "gpt2_scratch" and self.scratch is None:
            self.scratch = ScratchGPT2()
        return self


# ---------------------------------------------------------------- eval / reasoners


class LLMReasonerConfig(_Strict):
    """Schema for the (stubbed) API reasoner. API keys come from env vars, never from the repo."""

    provider: str = "anthropic"
    model: str = "claude-sonnet-5-5"
    api_key_env: str = "ANTHROPIC_API_KEY"
    max_tokens: int = 512
    temperature: float = 0.0


class EvalConfig(_Strict):
    reasoners: list[Literal["oracle", "direct", "oracle_filter", "llm"]] = Field(
        default_factory=lambda: ["oracle", "direct"]
    )
    max_turns: list[int] = Field(default_factory=lambda: [1, 2, 3, 4])
    max_new_tokens_single: int = 16
    max_new_tokens_list: int = 96
    batch_size: int = 64
    probe_n_per_relation: int = 100
    listlen_bins: list[int] = Field(default_factory=lambda: [1, 2, 4, 8, 16])  # lower edges
    attribution_turns: int = 4
    llm: LLMReasonerConfig = Field(default_factory=LLMReasonerConfig)


# ---------------------------------------------------------------- experiment


class ExpConfig(_Strict):
    name: str
    world: str  # path to world yaml
    model: str  # path to model yaml
    conditions: list[str] = Field(default_factory=lambda: ["F", "F+B", "F+J"])
    seeds: list[int] = Field(default_factory=lambda: [0])
    cards: CardsConfig = Field(default_factory=CardsConfig)
    eval: EvalConfig = Field(default_factory=EvalConfig)
    train: dict[str, Any] = Field(default_factory=dict)  # overrides for model.train
    results_dir: str = "results/runs"

    @model_validator(mode="after")
    def _check(self) -> ExpConfig:
        bad = [c for c in self.conditions if c not in CONDITIONS]
        if bad:
            raise ValueError(f"unknown conditions {bad}; valid: {CONDITIONS}")
        return self


class ResolvedExp(BaseModel):
    """An experiment config with its world and model configs loaded and overrides applied."""

    exp: ExpConfig
    world: WorldConfig
    model: ModelConfig

    def hash_payload(self) -> dict[str, Any]:
        """Everything that changes a run's outputs, except the seed and condition (in the run id)."""
        exp = self.exp.model_dump(mode="json", exclude={"seeds", "conditions", "results_dir"})
        for key, default in HASH_NEUTRAL_CARDS_DEFAULTS.items():
            if exp["cards"].get(key) == default:
                exp["cards"].pop(key, None)
        model = self.model.model_dump(mode="json")
        # Fields added after runs existed stay out of the hash at their default (old run ids stay valid).
        for key, default in HASH_NEUTRAL_TRAIN_DEFAULTS.items():
            if model["train"].get(key) == default:
                model["train"].pop(key, None)
        return {"exp": exp, "world": self.world.model_dump(mode="json"), "model": model}


HASH_NEUTRAL_CARDS_DEFAULTS: dict[str, Any] = {"join_budget_multiplier": None}
HASH_NEUTRAL_TRAIN_DEFAULTS: dict[str, Any] = {
    "stop_probe": "forward",
    "probe_n_per_kind": 192,
    "probe_max_new_tokens_list": 96,
    "fixed_epochs": None,
}


# ---------------------------------------------------------------- loading


def _read_yaml(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    return data


def load_world_config(path: str | Path) -> WorldConfig:
    return WorldConfig(**_read_yaml(path))


def load_model_config(path: str | Path) -> ModelConfig:
    return ModelConfig(**_read_yaml(path))


def load_exp_config(path: str | Path) -> ResolvedExp:
    exp = ExpConfig(**_read_yaml(path))
    world = load_world_config(exp.world)
    model = load_model_config(exp.model)
    if exp.train:
        merged = model.train.model_dump() | exp.train
        model = model.model_copy(update={"train": TrainConfig(**merged)})
    return ResolvedExp(exp=exp, world=world, model=model)
