"""Post-hoc join diagnostic (no GPU), added after the first v3 night (decisions.md, entry 24).

For every run whose memory has join cards: direct-reasoner accuracy on set questions split by whether the
question's composition is in the trained join set ("covered") or not, next to the gold-plan accuracy and the
share of questions that at least one of the two reasoners gets right. The last column is an upper bound for a
reasoner that picks the right strategy per question; no such reasoner exists in the harness. Diagnosis only,
not pre-registered.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from statistics import mean

from ixmem.utils.io import read_json, read_jsonl

SET_TYPES = ("intersect", "shared")
DIRECT, PLAN = ("direct", "4"), ("oracle", "4")


def _covered_ids(run_dir: Path) -> tuple[set[str], dict[str, dict]]:
    from ixmem.cards.build import cards_path
    from ixmem.config import ResolvedExp

    cfg = read_json(run_dir / "config.json")
    resolved = ResolvedExp.model_validate(cfg["config"])
    cards = read_jsonl(cards_path(resolved, cfg["condition"], int(cfg["seed"])))
    comps = {c["composition_id"] for c in cards if c.get("kind") == "join"}
    qs = {q["id"]: q for q in read_jsonl(resolved.world.out_dir / "questions" / "test.jsonl")}
    return comps, qs


def join_split(runs: list[dict]) -> dict[tuple[str, float, str], dict[str, list[float]]]:
    """(condition, m, qtype) -> column -> per-seed values (fractions)."""
    out: dict[tuple[str, float, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for m in runs:
        if "J" not in m["condition"] or "_dir" not in m:
            continue
        rd = Path(m["_dir"])
        if not (rd / "predictions.jsonl").is_file():
            continue
        comps, qs = _covered_ids(rd)
        res: dict[str, dict[tuple[str, str], bool]] = defaultdict(dict)
        for p in read_jsonl(rd / "predictions.jsonl"):
            res[p["question_id"]][(p["reasoner"], str(p["max_turns"]))] = bool(p["correct"])
        mult = float((m.get("budget") or {}).get("join_budget_multiplier") or 1)
        for t in SET_TYPES:
            ids = [i for i, q in qs.items() if q["type"] == t and DIRECT in res[i] and PLAN in res[i]]
            cov = [i for i in ids if qs[i]["composition_id"] in comps]
            unc = [i for i in ids if qs[i]["composition_id"] not in comps]
            if not ids:
                continue
            cell = out[(m["condition"], mult, t)]
            cell["coverage"].append(len(cov) / len(ids))
            cell["direct_covered"].append(mean(res[i][DIRECT] for i in cov) if cov else float("nan"))
            cell["direct_uncovered"].append(mean(res[i][DIRECT] for i in unc) if unc else float("nan"))
            cell["plan"].append(mean(res[i][PLAN] for i in ids))
            cell["either"].append(mean(res[i][DIRECT] or res[i][PLAN] for i in ids))
    return out


def fmt_pct(v: list[float]) -> str:
    v = [x for x in v if x == x]
    return f"{100 * mean(v):.1f}" if v else "-"


def join_split_table(runs: list[dict]) -> str:
    split = join_split(runs)
    if not split:
        return ""
    cols = ("coverage", "direct_covered", "direct_uncovered", "plan", "either")
    rows = [
        f"| {c} | {mult:g} | {t} | {len(by['plan'])} | " + " | ".join(fmt_pct(by[k]) for k in cols) + " |"
        for (c, mult, t), by in sorted(split.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2]))
    ]
    head = (
        "| condition | m | type | seeds | join coverage | direct, covered | direct, not covered | gold plan "
        "| either |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    )
    note = (
        "\n\nPost-hoc diagnostic (not pre-registered), tiny world, %, mean over seeds. Direct reasoner (T = 4) "
        "accuracy on test questions whose composition is in the trained join set (covered) and on the others; "
        "gold-plan reasoner (T = 4) on all; 'either' = share answered correctly by at least one of the two, an "
        "upper bound for a reasoner that would choose the right strategy per question (no such reasoner exists "
        "here).\n"
    )
    return head + "\n".join(rows) + note
