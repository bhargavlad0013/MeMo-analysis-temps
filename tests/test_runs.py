"""run_id stability, resumability, skip-if-done."""

from __future__ import annotations

import re

import pytest

from ixmem import pipeline
from ixmem.config import ResolvedExp, load_exp_config
from ixmem.utils.io import write_json
from ixmem.utils.runs import config_hash, is_done, make_run_id, run_dir


def _resolved(tmp_path) -> ResolvedExp:
    r = load_exp_config("configs/exp/smoke.yaml")
    exp = r.exp.model_copy(update={"results_dir": str(tmp_path / "runs")})
    world = r.world.model_copy(update={"data_dir": str(tmp_path / "data")})
    return ResolvedExp(exp=exp, world=world, model=r.model)


def test_run_id_format_and_stability(tmp_path):
    r = _resolved(tmp_path)
    rid = make_run_id(r, "F+B", 0)
    assert rid == make_run_id(_resolved(tmp_path), "F+B", 0)
    assert re.fullmatch(r"smoke_F\+B_gpt2s_s0_[0-9a-f]{8}", rid)
    assert make_run_id(r, "F+B", 1) != rid


def test_hash_ignores_seed_list_but_not_hyperparameters(tmp_path):
    r = _resolved(tmp_path)
    h = config_hash(r)
    more_seeds = r.model_copy(update={"exp": r.exp.model_copy(update={"seeds": [0, 1, 2]})})
    assert config_hash(more_seeds) == h
    new_lr = r.model_copy(
        update={"model": r.model.model_copy(update={"train": r.model.train.model_copy(update={"lr": 1e-4})})}
    )
    assert config_hash(new_lr) != h


def test_skip_if_done(tmp_path, monkeypatch):
    r = _resolved(tmp_path)
    monkeypatch.setattr(pipeline, "ensure_cards", lambda *a, **k: None)
    for cond in r.exp.conditions:
        write_json(run_dir(r, cond, 0) / "metrics.json", {"done": True})

    def boom(*a, **k):
        raise AssertionError("should have been skipped")

    monkeypatch.setattr(pipeline, "train_run", boom)
    monkeypatch.setattr(pipeline, "eval_run", boom)
    done = pipeline.run_experiment(r)
    assert len(done) == len(r.exp.conditions)


def test_resume_runs_only_missing(tmp_path, monkeypatch):
    r = _resolved(tmp_path)
    monkeypatch.setattr(pipeline, "ensure_cards", lambda *a, **k: None)
    write_json(run_dir(r, "F", 0) / "metrics.json", {"done": True})
    calls = []
    monkeypatch.setattr(pipeline, "train_run", lambda rr, c, s: calls.append(("train", c)))
    monkeypatch.setattr(pipeline, "eval_run", lambda rr, c, s: calls.append(("eval", c)))
    pipeline.run_experiment(r)
    assert ("train", "F") not in calls and ("train", "F+B") in calls and ("eval", "F+J") in calls


def test_train_run_skips_when_trained(tmp_path, monkeypatch):
    r = _resolved(tmp_path)
    rd = run_dir(r, "F", 0)
    write_json(rd / "train_summary.json", {"epochs": 1})
    import ixmem.memory.train as train_mod

    monkeypatch.setattr(train_mod, "train_memory", lambda *a, **k: pytest.fail("retrained"))
    assert pipeline.train_run(r, "F", 0) == rd
    assert not is_done(rd)
