"""M0: CLI lists every command, configs load, hardware recommendation is sane."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from ixmem.cli import app
from ixmem.config import CONDITIONS, load_exp_config, load_model_config, load_world_config
from ixmem.utils.hw import inspect_hw, recommend
from ixmem.utils.seed import derive_seed

COMMANDS = ["world", "cards", "questions", "train", "eval", "run", "report", "paper", "hw"]


def test_help_lists_all_commands():
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    for cmd in COMMANDS:
        assert cmd in result.output


def test_all_configs_load():
    for p in Path("configs/world").glob("*.yaml"):
        load_world_config(p)
    for p in Path("configs/model").glob("*.yaml"):
        load_model_config(p)
    for p in Path("configs/exp").glob("*.yaml"):
        r = load_exp_config(p)
        assert set(r.exp.conditions) <= set(CONDITIONS)


def test_recommend():
    assert recommend(False, None, False)[0] == "fp32"
    assert recommend(True, 4.0, True) == ("bf16", "configs/model/smollm_135m.yaml")
    assert recommend(True, 4.0, False)[0] == "fp16"


def test_inspect_hw_runs():
    info = inspect_hw()
    assert info.recommended_model_config.endswith(".yaml")


def test_derive_seed_stable():
    assert derive_seed(0, "a") == derive_seed(0, "a")
    assert derive_seed(0, "a") != derive_seed(0, "b")
    assert derive_seed(0, "a") != derive_seed(1, "a")
