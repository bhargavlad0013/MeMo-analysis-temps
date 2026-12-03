"""Counting analysis (`ixmem analyze-cost`, SPEC_v3 §4.7): what an index costs vs. what joins cost, per world.

No training. For each world:
  index:  B0 = forward-card tokens, dB = backward-card tokens (the index's extra cost over F)
  joins:  every join-able composition (chain2, chain3, intersect, shared) rendered as in the kill test
          (1 A template per form). Pool tokens are estimated from a per-kind random sample of compositions
          (exact when the pool is smaller than the sample). Uniform joins in a random order cover a fraction x
          of the pool, and in expectation of the test compositions, with x * pool tokens.
  oracle: exact tokens of the test compositions of join-able kinds (what F+J_oracle needs to cover them all).
Ratios are reported in units of dB, i.e. as the budget multiplier m that would be needed.
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from ixmem.config import JOIN_KINDS, CardsConfig, WorldConfig, load_model_config, load_world_config
from ixmem.utils.io import read_jsonl, write_json

COVER = (0.5, 0.9, 1.0)
FIELDS = ["world", "entities", "persons", "facts", "B0", "dB", "pool_compositions", "pool_tokens",
          "pool_tokens_sampled_from", "uniform_50", "uniform_90", "uniform_100", "oracle_compositions",
          "oracle_tokens", "m_uniform_50", "m_uniform_90", "m_uniform_100", "m_oracle"]  # fmt: skip


def analyze_world(world: WorldConfig, tokenizer: str, cards: CardsConfig, n_sample: int, seed: int) -> dict:
    from ixmem.cards.backward import backward_cards
    from ixmem.cards.budget import annotate_tokens, total_tokens
    from ixmem.cards.build import _JoinRenderer
    from ixmem.cards.forward import forward_cards
    from ixmem.pipeline import ensure_world_and_questions
    from ixmem.utils.tok import get_tokenizer
    from ixmem.world.compose import KB, join_compositions

    ensure_world_and_questions(world)
    kb = KB.load(world.out_dir)
    tok = get_tokenizer(tokenizer)
    fwd = forward_cards(kb, cards.forms)
    bwd, _ = backward_cards(kb, cards.forms, cards.max_list_len)
    annotate_tokens(tok, fwd)
    annotate_tokens(tok, bwd)
    b0, d_b = total_tokens(fwd), total_tokens(bwd)
    del fwd, bwd

    pool = join_compositions(kb, cards.join_kinds, world.shared_relations)
    renderer = _JoinRenderer(kb, tok, cards.forms, cards.join_templates_per_form)
    by_kind: dict[str, list] = defaultdict(list)
    for c in pool:
        by_kind[c.kind].append(c)
    rng = random.Random(seed)
    pool_tokens, sampled = 0.0, 0
    for _, comps in sorted(by_kind.items()):
        sample = comps if len(comps) <= n_sample else rng.sample(comps, n_sample)
        pool_tokens += len(comps) * mean(renderer.cost(c) for c in sample)
        sampled += len(sample)
        renderer._cache.clear()  # keep memory flat on large pools

    by_id = {c.id: c for c in pool}
    test = read_jsonl(world.out_dir / "questions" / "test.jsonl")
    oracle_ids = {
        q["composition_id"] for q in test if q["type"] in JOIN_KINDS and q["composition_id"] in by_id
    }
    oracle_tokens = sum(renderer.cost(by_id[i]) for i in oracle_ids)

    ents = Counter(e["type"] for e in kb.entities.values())
    stats = {"entities": dict(ents), "n_entities": sum(ents.values()), "n_facts": len(kb.facts),
             "facts_by_relation": dict(Counter(f["relation"] for f in kb.facts)),
             "join_pool_by_kind": {k: len(v) for k, v in sorted(by_kind.items())}}  # fmt: skip
    write_json(world.out_dir / "stats.json", stats)
    row: dict[str, Any] = {
        "world": world.name, "entities": stats["n_entities"], "persons": ents.get("person", 0),
        "facts": stats["n_facts"], "B0": b0, "dB": d_b, "pool_compositions": len(pool),
        "pool_tokens": round(pool_tokens), "pool_tokens_sampled_from": sampled,
        "oracle_compositions": len(oracle_ids), "oracle_tokens": oracle_tokens,
        "m_oracle": oracle_tokens / d_b,
    }  # fmt: skip
    for x in COVER:
        row[f"uniform_{round(100 * x)}"] = round(x * pool_tokens)
        row[f"m_uniform_{round(100 * x)}"] = x * pool_tokens / d_b
    return row


def analyze_cost(
    worlds: list[str], model_cfg: str, out_dir: Path, n_sample: int = 2000, seed: int = 0
) -> list[Path]:
    from ixmem.report.collect import write_csv

    tokenizer = load_model_config(model_cfg).tokenizer
    rows = [analyze_world(load_world_config(w), tokenizer, CardsConfig(), n_sample, seed) for w in worlds]
    csv = out_dir / "cost_analysis.csv"
    write_csv(csv, rows, FIELDS)
    fig = out_dir / "figures" / "v3" / "cost_vs_world.png"
    fig_cost(rows, fig)
    table = out_dir / "tables" / "v3" / "cost_analysis.md"
    table.parent.mkdir(parents=True, exist_ok=True)
    table.write_text(cost_table(rows), encoding="utf-8")
    return [csv, fig, table]


def cost_table(rows: list[dict]) -> str:
    head = ("| world | persons | facts | index dB | uniform joins 50% | 90% | 100% | oracle joins |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |")  # fmt: skip
    lines = [
        f"| {r['world']} | {r['persons']:,} | {r['facts']:,} | {r['dB']:,} | {r['m_uniform_50']:.1f} dB | "
        f"{r['m_uniform_90']:.1f} dB | {r['m_uniform_100']:.1f} dB | {r['m_oracle']:.1f} dB |"
        for r in rows
    ]
    note = ("\n\nTokens per epoch. dB = tokens of all backward cards (the index's extra cost over forward cards). "
            "Join columns: tokens needed, in multiples of dB (= the budget multiplier m), for uniform joins to "
            "cover 50/90/100% of all join-able compositions (expected, random order; pool cost estimated from a "
            "per-kind sample) and for oracle joins to cover every test composition (exact).")  # fmt: skip
    return head + "\n" + "\n".join(lines) + note + "\n"


def fig_cost(rows: list[dict], path: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    x = [r["facts"] for r in rows]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
    series = [("dB", "index (backward cards)", "o-"), ("uniform_90", "uniform joins, 90% coverage", "s--"),
              ("uniform_100", "uniform joins, 100% coverage", "s-"), ("oracle_tokens", "oracle joins (test only)", "^:")]  # fmt: skip
    for key, label, style in series:
        a.plot(x, [r[key] for r in rows], style, label=label)
    a.set(xscale="log", yscale="log", xlabel="facts in the world", ylabel="tokens per epoch",
          title="Cost of the index vs. joins")  # fmt: skip
    a.legend(fontsize=8)
    for key, label, style in series[1:]:
        b.plot(x, [r[key] / r["dB"] for r in rows], style, label=label)
    b.set(xscale="log", yscale="log", xlabel="facts in the world", ylabel="join tokens / dB  (= m needed)",
          title="Join budget needed, in units of the index")  # fmt: skip
    b.axhline(1, color="grey", lw=0.8)
    for ax in (a, b):
        for r, xi in zip(rows, x, strict=True):
            ax.annotate(r["world"], (xi, ax.get_ylim()[0]), fontsize=7, ha="center", va="bottom")
    b.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
