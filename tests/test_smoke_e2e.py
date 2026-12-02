"""Full smoke pipeline on CPU (world -> questions -> cards -> train -> eval), a few epochs only."""

from __future__ import annotations

import pytest

from ixmem.config import ResolvedExp, load_exp_config
from ixmem.pipeline import run_experiment
from ixmem.utils.io import read_json, read_jsonl
from ixmem.utils.runs import run_dir


@pytest.mark.slow
def test_smoke_pipeline_cpu(tmp_path):
    r = load_exp_config("configs/exp/smoke.yaml")
    train = r.model.train.model_copy(update={"device": "cpu", "max_epochs": 2})
    r = ResolvedExp(
        exp=r.exp.model_copy(
            update={"results_dir": str(tmp_path / "runs"), "conditions": ["F", "F+B", "F+J"]}
        ),
        world=r.world.model_copy(update={"data_dir": str(tmp_path / "data")}),
        model=r.model.model_copy(update={"train": train}),
    )
    done = run_experiment(r)
    assert len(done) == 3
    for cond in ["F", "F+B", "F+J"]:
        rd = run_dir(r, cond, 0)
        m = read_json(rd / "metrics.json")
        assert m["condition"] == cond and m["train"]["epochs"] <= 2
        assert set(m["accuracy"]) == {"fwd1", "bwd1", "chain2", "chain3", "intersect", "shared", "compare"}
        for T, a in m["failure_attribution"].items():
            assert sum(a["labels"].values()) == a["total_wrong"], T
            assert a["labels"]["set_op"] == 0
        assert m["error_model"]["by_type"]
        preds = read_jsonl(rd / "predictions.jsonl")
        assert len(preds) == m["n_test_questions"] * (2 * 4 + 1)  # 2 reasoners x 4 turn budgets + filter
        assert "oracle_filter" in m["accuracy"]["intersect"] and m["mean_memory_calls"]["oracle_filter"]
        assert m["error_model_v2"]["by_type"] and "mean_abs_error_multistep" in m["error_model"]
        assert (rd / "predictions_dev.jsonl").is_file()
    # second call is a no-op (resumable)
    assert run_experiment(r) == done
