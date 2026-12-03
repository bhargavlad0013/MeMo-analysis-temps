"""Overnight job queue (`ixmem queue`): train + evaluate runs in priority order until a deadline.

Each job is one (experiment config, condition, seed). Jobs whose metrics.json exists are skipped (resumable).
A job starts only if its estimated duration ends before the deadline; otherwise it is skipped and later,
smaller jobs may still run. Train and eval run as subprocesses (one model on the GPU at a time); every step is
appended to docs/experiment_timings.md.

Estimates: seconds per training token per epoch, measured on reference runs (kill test v2), times the job's
tokens per epoch (B0 + m * dB for join conditions) times its expected epochs (fixed_epochs, or the mean
epochs of the reference runs of the same condition family), plus the mean reference evaluation time.
"""

from __future__ import annotations

import glob
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any

import yaml

from ixmem.config import ResolvedExp, load_exp_config
from ixmem.utils.io import read_json
from ixmem.utils.runs import is_done, run_dir

TIMINGS = Path("docs/experiment_timings.md")
FAMILY = {"F": ["F"], "F+B": ["F+B"], "F+J": ["F+J"], "F+J_oracle": ["F+J_oracle"], "F+B+J": ["F+B", "F+J"]}


def load_plan(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        plan = yaml.safe_load(f)
    return plan["jobs"]


def _reference(runs_glob: str) -> dict[str, Any]:
    runs = [read_json(Path(p)) for p in glob.glob(runs_glob)]
    if not runs:
        raise FileNotFoundError(f"no reference runs match {runs_glob}")
    sec_per_tok = mean(
        m["train"]["train_time_s"] / (m["budget"]["tokens"] * m["train"]["epochs"]) for m in runs
    )
    epochs: dict[str, list[int]] = {}
    for m in runs:
        epochs.setdefault(m["condition"], []).append(m["train"]["epochs"])
    return {"sec_per_tok": sec_per_tok, "epochs": {c: mean(v) for c, v in epochs.items()},
            "eval_s": mean(m["eval"]["time_s"] for m in runs)}  # fmt: skip


def _world_budget(resolved: ResolvedExp) -> tuple[int, int] | None:
    for p in sorted(Path(resolved.world.out_dir, "cards").rglob("budget_s*.json")):
        b = read_json(p)
        return b["B0"], b["B1"]
    return None


def estimate_minutes(resolved: ResolvedExp, condition: str, ref: dict[str, Any]) -> float:
    wb = _world_budget(resolved)
    if wb is None:  # world not built yet: assume tiny-sized (logged as a rough guess by the caller)
        wb = (211_056, 256_871)
    b0, b1 = wb
    m = resolved.exp.cards.join_budget_multiplier or 1.0
    d_b = b1 - b0
    tokens = {"F": b0, "F+B": b1, "F+J": b0 + m * d_b, "F+J_oracle": b0 + m * d_b, "F+B+J": b0 + m * d_b}[
        condition
    ]
    tc = resolved.model.train
    fam = [ref["epochs"][c] for c in FAMILY[condition] if c in ref["epochs"]]
    epochs = tc.fixed_epochs or (max(fam) if fam else tc.max_epochs)
    return (ref["sec_per_tok"] * tokens * epochs + ref["eval_s"]) / 60


def plan_rows(jobs: list[dict], ref: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for j in jobs:
        r = load_exp_config(j["config"])
        rd = run_dir(r, j["condition"], j["seed"])
        rows.append({**j, "resolved": r, "run": rd.name, "done": is_done(rd),
                     "est_min": estimate_minutes(r, j["condition"], ref)})  # fmt: skip
    return rows


def format_plan(rows: list[dict[str, Any]]) -> str:
    out, cum = [], 0.0
    for r in rows:
        est = 0.0 if r["done"] else r["est_min"]
        cum += est
        state = "done" if r["done"] else f"{est:6.0f} min   cum {cum / 60:5.1f} h"
        out.append(f"{r['id']:5s} {r['run']:52s} {state}")
    return "\n".join(out)


def _log_timing(job: str, start: datetime, end: datetime, status: str) -> None:
    if not TIMINGS.is_file():
        TIMINGS.write_text(
            "| date | job | start | end | minutes | status |\n| --- | --- | --- | --- | --- | --- |\n"
        )
    with TIMINGS.open("a", encoding="utf-8") as f:
        f.write(f"| {start:%Y-%m-%d} | {job} | {start:%H:%M:%S} | {end:%H:%M:%S} | "
                f"{(end - start).total_seconds() / 60:.1f} | {status} |\n")  # fmt: skip


def _step(cmd: str, job: dict, label: str) -> bool:
    start = datetime.now()
    print(f"[{start:%H:%M:%S}] START {label}", flush=True)
    rc = subprocess.call([sys.executable, "-m", "ixmem.cli", cmd, "-c", job["config"],
                          "--condition", job["condition"], "--seed", str(job["seed"])])  # fmt: skip
    end = datetime.now()
    _log_timing(label, start, end, "ok" if rc == 0 else f"failed rc={rc}")
    print(f"[{end:%H:%M:%S}] END {label} ({(end - start).total_seconds() / 60:.1f} min, rc={rc})", flush=True)
    return rc == 0


def run_queue(rows: list[dict[str, Any]], deadline: datetime) -> None:
    for r in rows:
        name = f"{r['id']} {Path(r['config']).stem} {r['condition']} s{r['seed']}"
        if r["done"]:
            print(f"skip {name}: done", flush=True)
            continue
        finish = time.time() + 60 * r["est_min"]
        if finish > deadline.timestamp():
            print(f"skip {name}: est {r['est_min']:.0f} min would end after {deadline:%H:%M}", flush=True)
            _log_timing(
                f"train {name}", datetime.now(), datetime.now(), f"skipped (est {r['est_min']:.0f} min)"
            )
            continue
        if _step("train", r, f"train {name}"):
            _step("eval", r, f"eval {name}")
