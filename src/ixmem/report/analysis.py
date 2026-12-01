"""Extra analyses that need local run files (predictions.jsonl, card files), not just metrics.json.

- coverage split: accuracy on join-able test questions whose composition IS in the condition's join set
  (covered) vs NOT (uncovered). Separates "joins were never trained for this" from "joins did not transfer".
Returns None when the local files are missing (e.g. on a fresh clone), so reports still build.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from ixmem.config import JOIN_KINDS
from ixmem.utils.io import iter_jsonl, read_json


def _paths(run: dict) -> tuple[Path, Path, Path] | None:
    rd = Path(run["_dir"])
    cfg_p, pred_p = rd / "config.json", rd / "predictions.jsonl"
    if not (cfg_p.is_file() and pred_p.is_file()):
        return None
    cfg = read_json(cfg_p)["config"]
    world = Path(cfg["world"]["data_dir"]) / cfg["world"]["name"]
    cards = (
        world
        / "cards"
        / cfg["model"]["tokenizer"].replace("/", "__")
        / f"{run['condition']}_s{run['seed']}.jsonl"
    )
    test = world / "questions" / "test.jsonl"
    if not (cards.is_file() and test.is_file()):
        return None
    return pred_p, cards, test


def coverage_split(runs: list[dict], T: int = 4) -> dict | None:
    """{condition: {type: {reasoner: {"covered": [correct, n], "uncovered": [correct, n]}}}}, pooled over seeds."""
    out: dict = defaultdict(
        lambda: defaultdict(lambda: defaultdict(lambda: {"covered": [0, 0], "uncovered": [0, 0]}))
    )
    used = 0
    for run in runs:
        paths = _paths(run)
        if paths is None:
            continue
        pred_p, cards_p, test_p = paths
        joined = {c["composition_id"] for c in iter_jsonl(cards_p) if c["kind"] == "join"}
        if not joined:
            continue
        comp = {q["id"]: q["composition_id"] for q in iter_jsonl(test_p) if q["type"] in JOIN_KINDS}
        for p in iter_jsonl(pred_p):
            if p["max_turns"] != T or p["question_id"] not in comp:
                continue
            key = "covered" if comp[p["question_id"]] in joined else "uncovered"
            cell = out[run["condition"]][p["type"]][p["reasoner"]][key]
            cell[0] += int(p["correct"])
            cell[1] += 1
        used += 1
    if not used:
        return None
    return {c: {t: dict(r) for t, r in d.items()} for c, d in out.items()}


def coverage_split_table(split: dict, conditions: list[str]) -> str:
    def pct(cell: list[int]) -> str:
        return f"{100 * cell[0] / cell[1]:.1f} (n={cell[1]})" if cell[1] else "–"

    rows = []
    for c in conditions:
        for t in JOIN_KINDS:
            r = split.get(c, {}).get(t)
            if not r:
                continue
            rows.append([c, t, pct(r["direct"]["covered"]), pct(r["direct"]["uncovered"]),
                         pct(r["oracle"]["covered"]), pct(r["oracle"]["uncovered"])])  # fmt: skip
    header = ["condition", "type", "direct covered", "direct uncovered", "oracle covered", "oracle uncovered"]
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join([" --- "] * len(header)) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    note = "\nAccuracy (%) at max_turns = 4 on join-able test questions whose composition is in the condition's join "
    note += "set (covered) or not (uncovered); counts pooled over seeds.\n"
    return "\n".join(lines) + "\n" + note
