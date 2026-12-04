"""Post-hoc diagnostics read from stored run outputs (no GPU): added after kill test v2 (decisions.md, entry 22).

- `template_split_table`: forward probe accuracy per query-phrasing template (set B), with the share of wrong
  answers whose entity type differs from the gold one, to find phrasings that break for one relation.
- `shared_calibration_table`: error model v2's shared prediction (per-name independence) next to a variant that
  uses the dev exact-set rate of the backward step instead, and the observed accuracy.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

from ixmem.report.collect import conditions_present
from ixmem.utils.io import read_json, read_jsonl

MAX_ACC_SHOWN = 0.8  # a template row is shown when some condition's mean accuracy is below this


def template_key(prompt: str) -> str:
    """Prompt with the entity name replaced by X: 'Q: What is the alma mater of X? A:'."""
    body = prompt[3:] if prompt.startswith("Q: ") else prompt
    first, _, rest = body.partition(" ")
    rest = re.sub(r"\b[A-Z][a-z]+\b", "X", rest)
    rest = re.sub(r"X(?: X)+", "X", rest).replace("the X", "X")
    return f"Q: {first} {rest}"


def _etype(entity_id: str) -> str:
    return entity_id.rsplit("_", 1)[0]


def template_split(
    runs: list[dict], kind: str = "fwd"
) -> dict[tuple[str, str], dict[str, list[tuple[float, float]]]]:
    """(relation, template) -> condition -> per-seed (accuracy, wrong-type share of wrong answers)."""
    out: dict[tuple[str, str], dict[str, list[tuple[float, float]]]] = defaultdict(lambda: defaultdict(list))
    for m in runs:
        path = Path(m["_dir"]) / "probes.jsonl"
        if not path.is_file():
            continue
        cells: dict[tuple[str, str], list[tuple[bool, bool]]] = defaultdict(list)
        for r in read_jsonl(path):
            if r["side"] != "B" or r["kind"] != kind:
                continue
            wrong_type = (
                not r["correct"]
                and bool(r["gold"])
                and any(_etype(p) != _etype(r["gold"][0]) for p in r["parsed"])
            )
            cells[(r["relation"], template_key(r["prompt"]))].append((r["correct"], wrong_type))
        for key, v in cells.items():
            n_wrong = sum(not c for c, _ in v)
            out[key][m["condition"]].append(
                (mean(c for c, _ in v), sum(w for _, w in v) / n_wrong if n_wrong else 0.0)
            )
    return out


def template_split_table(runs: list[dict], kind: str = "fwd") -> str:
    """kind="fwd": only templates below MAX_ACC_SHOWN somewhere; kind="bwd": every template (exact-set match)."""
    split = template_split(runs, kind)
    conds = conditions_present(runs)
    rows = []
    for (rel, tpl), by_c in sorted(split.items()):
        accs = {c: mean(a for a, _ in v) for c, v in by_c.items()}
        if not accs or (kind == "fwd" and min(accs.values()) >= MAX_ACC_SHOWN):
            continue
        cells = []
        for c in conds:
            v = by_c.get(c)
            cells.append(f"{100 * accs[c]:.0f} ({100 * mean(w for _, w in v):.0f})" if v else "-")
        rows.append(f"| {rel} | {tpl.replace('|', '/')} | " + " | ".join(cells) + " |")
    if not rows:
        return ""
    head = (
        "| relation | query phrasing (B) | "
        + " | ".join(conds)
        + " |\n| --- | --- | "
        + " | ".join("---" for _ in conds)
        + " |"
    )
    what = "Forward" if kind == "fwd" else "Backward (exact-set)"
    shown = (
        f" Only templates where some condition is below {100 * MAX_ACC_SHOWN:.0f}% are shown."
        if kind == "fwd"
        else " Conditions without backward cards are near 0 by construction."
    )
    note = (
        f"\n\n{what} probe accuracy (%) per query-phrasing template, mean over seeds; in brackets, the share (%) "
        f"of wrong answers naming an entity of the wrong type (e.g. a person for a university).{shown}"
    )
    return head + "\n" + "\n".join(rows) + note + "\n"


def bwd_by_seed_table(runs: list[dict], condition: str = "F+B") -> str:
    """One row per seed of `condition`: shared accuracy (gold plan, T=4) and the backward-probe exact-set accuracy
    of every query template that is below MAX_ACC_SHOWN in at least one seed."""
    rs = sorted((m for m in runs if m["condition"] == condition), key=lambda m: m["seed"])
    per = [{k: v[condition][0][0] for k, v in template_split([m], "bwd").items()} for m in rs]
    weak = sorted({k for p in per for k, a in p.items() if a < MAX_ACC_SHOWN})
    if not rs or not weak:
        return ""
    head = "| seed | shared (gold plan) | " + " | ".join(f"{r}: {t[3:]}" for r, t in weak) + " |"
    sep = "| --- | --- | " + " | ".join("---" for _ in weak) + " |"
    rows = [
        f"| {m['seed']} | {100 * m['accuracy']['shared']['oracle']['4']['acc']:.1f} | "
        + " | ".join(f"{100 * p[k]:.0f}" if k in p else "-" for k in weak) + " |"
        for m, p in zip(rs, per, strict=True)
    ]  # fmt: skip
    note = (
        f"\n\n{condition}, one row per seed: shared-question accuracy and the backward-probe exact-set accuracy "
        f"(%) of each query phrasing that is below {100 * MAX_ACC_SHOWN:.0f}% in some seed. Every other backward "
        "phrasing is above that in every seed.\n"
    )
    return head + "\n" + sep + "\n" + "\n".join(rows) + note


def shared_calibration(runs: list[dict]) -> dict[str, list[tuple[float, float, float]]]:
    """condition -> per-seed (v2 independence prediction, exact-rate variant, observed) for shared questions."""
    from ixmem.config import ResolvedExp
    from ixmem.eval import error_model_v2 as em
    from ixmem.eval.attribution import gold_step_outputs
    from ixmem.world.compose import KB
    from ixmem.world.stats import bin_label

    kbs: dict[str, tuple] = {}
    out: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
    for m in runs:
        rd = Path(m["_dir"])
        v2 = (m.get("error_model_v2") or {}).get("by_type", {}).get("shared")
        if v2 is None or not (rd / "predictions_dev.jsonl").is_file():
            continue
        resolved = ResolvedExp.model_validate(read_json(rd / "config.json")["config"])
        wdir = str(resolved.world.out_dir)
        if wdir not in kbs:
            kb = KB.load(resolved.world.out_dir)
            dev = read_jsonl(resolved.world.out_dir / "questions" / "dev.jsonl")
            test = [
                q
                for q in read_jsonl(resolved.world.out_dir / "questions" / "test.jsonl")
                if q["type"] == "shared"
            ]
            kbs[wdir] = (kb, dev, [gold_step_outputs(kb, q["plan"]) for q in dev], test,
                         [gold_step_outputs(kb, q["plan"]) for q in test])  # fmt: skip
        kb, dev, dev_gold, test, test_gold = kbs[wdir]
        by_id = {t["question_id"]: t for t in read_jsonl(rd / "predictions_dev.jsonl")}
        bins = resolved.exp.eval.listlen_bins
        cal = em.calibrate(dev, [by_id[q["id"]] for q in dev], dev_gold, bins)
        probes_b = m["probes"]["B"]
        exact = []
        for q, g in zip(test, test_gold, strict=True):
            b = bin_label(max(1, len(g[1])), bins)
            exact.append(
                em._pf(cal, q["plan"][0]["relation"], probes_b)
                * em._bwd_stat(cal, q["plan"][1]["relation"], b, 2)
            )
        out[m["condition"]].append((v2["predicted"], mean(exact) if exact else 0.0, v2["observed"]))
    return out


def shared_calibration_table(runs: list[dict]) -> str:
    cal = shared_calibration(runs)
    if not cal:
        return ""
    rows = []
    for c in conditions_present(runs):
        v = cal.get(c)
        if v:
            rows.append(
                f"| {c} | " + " | ".join(f"{100 * mean(x[i] for x in v):.1f}" for i in range(3)) + " |"
            )
    return (
        "| condition | v2 prediction (per-name independence) | exact-rate variant (post hoc) | observed |\n"
        "| --- | --- | --- | --- |\n" + "\n".join(rows) +
        "\n\nShared questions, oracle reasoner, T = 4, mean over seeds (%). The variant replaces the per-name "
        "product (recall to the power n-1, times 1 - extra) by the dev exact-set rate of the backward step; it was added after seeing the "
        "v2 miss and is a diagnosis, not a pre-registered model.\n"
    )  # fmt: skip
