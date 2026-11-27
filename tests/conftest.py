"""Shared test fixtures. Tests run on CPU; generated data goes to pytest tmp dirs."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _chdir_root(monkeypatch):
    """Config paths are repo-relative, so tests run from the repo root."""
    monkeypatch.chdir(ROOT)
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


def _build_env(tmp_root: Path, exp_cfg: str, conditions: list[str] | None = None):
    """Generate world, questions and cards for an experiment config into a temp data dir."""
    from ixmem.cards.build import build_conditions
    from ixmem.config import ResolvedExp, load_exp_config
    from ixmem.questions.generate import generate_and_write as gen_questions
    from ixmem.world.generate import generate_and_write as gen_world

    os.chdir(ROOT)
    r = load_exp_config(exp_cfg)
    world = r.world.model_copy(update={"data_dir": str(tmp_root / "data")})
    exp = r.exp.model_copy(update={"results_dir": str(tmp_root / "runs")})
    r = ResolvedExp(exp=exp, world=world, model=r.model)
    gen_world(r.world)
    gen_questions(r.world)
    build_conditions(r, 0, conditions or ["F", "F+B", "F+J", "F+B+J", "F+J_oracle"])
    return r


@pytest.fixture(scope="session")
def smoke_env(tmp_path_factory):
    return _build_env(tmp_path_factory.mktemp("smoke"), "configs/exp/smoke.yaml")


@pytest.fixture(scope="session")
def tiny_env(tmp_path_factory):
    return _build_env(tmp_path_factory.mktemp("tiny"), "configs/exp/killtest.yaml")
