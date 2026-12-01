"""Load run metrics from results/runs/* (the only source of results) and flatten them."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from ixmem.config import CONDITIONS
from ixmem.utils.io import read_json

SUMMARY_FIELDS = [
    "run_id", "exp", "condition", "seed", "model", "world", "type", "reasoner", "max_turns", "acc", "f1", "n",
    "tokens", "ratio_to_B1", "coverage", "train_epochs", "train_stop", "train_time_s", "train_peak_vram_gb",
    "best_train_probe_acc",
]  # fmt: skip


def load_runs(runs_dir: Path) -> list[dict[str, Any]]:
    runs = []
    for p in sorted(runs_dir.glob("*/metrics.json")):
        m = read_json(p)
        m["_dir"] = str(p.parent)
        runs.append(m)
    return runs


def summary_rows(runs: list[dict]) -> list[dict]:
    rows = []
    for m in runs:
        cov = m["coverage"]["by_type"]
        for qt, by_r in sorted(m["accuracy"].items()):
            for reasoner, by_t in sorted(by_r.items()):
                for T, v in sorted(by_t.items(), key=lambda kv: int(kv[0])):
                    rows.append(
                        {
                            "run_id": m["run_id"], "exp": m["exp"], "condition": m["condition"], "seed": m["seed"],
                            "model": m["model"], "world": m["world"], "type": qt, "reasoner": reasoner,
                            "max_turns": int(T), "acc": round(v["acc"], 6), "f1": round(v["f1"], 6), "n": v["n"],
                            "tokens": m["budget"]["tokens"], "ratio_to_B1": round(m["budget"]["ratio_to_B1"], 6),
                            "coverage": round(cov.get(qt, 0.0), 6), "train_epochs": m["train"]["epochs"],
                            "train_stop": m["train"]["stop_reason"], "train_time_s": m["train"]["train_time_s"],
                            "train_peak_vram_gb": m["train"]["peak_vram_gb"],
                            "best_train_probe_acc": round(m["train"]["best_train_probe_acc"], 6),
                        }
                    )  # fmt: skip
    return rows


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})


def by_exp(runs: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for m in runs:
        out[m["exp"]].append(m)
    return dict(out)


def conditions_present(runs: list[dict]) -> list[str]:
    present = {m["condition"] for m in runs}
    return [c for c in CONDITIONS if c in present]


def seed_stats(values: list[float]) -> tuple[float, float, float]:
    """(mean, min, max) over seeds."""
    return mean(values), min(values), max(values)


def acc_over_seeds(runs: list[dict], condition: str, qtype: str, reasoner: str, T: int) -> list[float]:
    vals = []
    for m in runs:
        if m["condition"] == condition:
            v = m["accuracy"].get(qtype, {}).get(reasoner, {}).get(str(T))
            if v is not None:
                vals.append(v["acc"])
    return vals
