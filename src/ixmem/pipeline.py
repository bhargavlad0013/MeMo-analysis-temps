"""Orchestration: world -> questions -> cards -> train -> eval, resumable and stale-safe."""

from __future__ import annotations

import logging
from pathlib import Path

from ixmem.config import ResolvedExp, WorldConfig
from ixmem.utils.io import canonical_json, read_json, sha256_hex, write_json
from ixmem.utils.runs import is_done, make_run_id, run_dir

log = logging.getLogger(__name__)


def _world_hash(world: WorldConfig) -> str:
    return sha256_hex(canonical_json(world.model_dump(mode="json")))[:16]


def ensure_world_and_questions(world: WorldConfig) -> None:
    """(Re)generate world and questions unless they exist for exactly this world config."""
    from ixmem.questions.generate import generate_and_write as gen_questions
    from ixmem.world.generate import generate_and_write as gen_world

    stamp = world.out_dir / "config_stamp.json"
    h = _world_hash(world)
    fresh = stamp.is_file() and read_json(stamp).get("world_hash") == h
    if not fresh or not (world.out_dir / "facts.jsonl").is_file():
        log.info("generating world %s", world.name)
        gen_world(world)
        fresh = False
    if not fresh or not (world.out_dir / "questions" / "test.jsonl").is_file():
        log.info("generating questions for %s", world.name)
        gen_questions(world)
    write_json(stamp, {"world_hash": h})


def _cards_hash(resolved: ResolvedExp) -> str:
    payload = {
        "world": _world_hash(resolved.world),
        "cards": resolved.exp.cards.model_dump(mode="json"),
        "tokenizer": resolved.model.tokenizer,
    }
    return sha256_hex(canonical_json(payload))[:16]


def ensure_cards(resolved: ResolvedExp, seed: int, conditions: list[str]) -> None:
    from ixmem.cards.build import budget_path, build_conditions, cards_path

    ensure_world_and_questions(resolved.world)
    h = _cards_hash(resolved)
    bp = budget_path(resolved, seed)
    budget = read_json(bp) if bp.is_file() else {}
    if budget.get("cards_hash") != h:
        budget = {}
    missing = [c for c in conditions if c not in budget or not cards_path(resolved, c, seed).is_file()]
    if missing:
        log.info("building cards %s (seed %d)", missing, seed)
        if not budget and bp.is_file():
            bp.unlink()  # stale: rebuild from scratch
        build_conditions(resolved, seed, missing)
        b = read_json(bp)
        b["cards_hash"] = h
        write_json(bp, b)


def run_config(resolved: ResolvedExp, condition: str, seed: int) -> dict:
    return {
        "run_id": make_run_id(resolved, condition, seed),
        "condition": condition,
        "seed": seed,
        "config": resolved.hash_payload(),
    }


def train_run(resolved: ResolvedExp, condition: str, seed: int) -> Path:
    from ixmem.cards.build import cards_path
    from ixmem.memory.train import train_memory
    from ixmem.world.compose import KB

    rd = run_dir(resolved, condition, seed)
    if (rd / "train_summary.json").is_file():
        log.info("train: %s already trained", rd.name)
        return rd
    ensure_cards(resolved, seed, [condition])
    write_json(rd / "config.json", run_config(resolved, condition, seed))
    kb = KB.load(resolved.world.out_dir)
    train_memory(
        resolved.model,
        cards_path(resolved, condition, seed),
        kb,
        rd,
        seed,
        resolved.exp.eval.max_new_tokens_single,
    )
    return rd


def eval_run(resolved: ResolvedExp, condition: str, seed: int) -> Path:
    from ixmem.eval.aggregate import evaluate_run

    rd = run_dir(resolved, condition, seed)
    if not (rd / "train_summary.json").is_file():
        raise FileNotFoundError(f"{rd} has no trained model; run `ixmem train` first")
    ensure_cards(resolved, seed, [condition])
    return evaluate_run(resolved, condition, seed, rd)


def run_experiment(resolved: ResolvedExp, seeds: list[int] | None = None) -> list[str]:
    """Every condition x seed; runs whose metrics.json exists are skipped (resumable).

    `seeds` restricts to a subset of the config's seeds (run ids do not depend on the seed list)."""
    done = []
    for seed in seeds if seeds is not None else resolved.exp.seeds:
        ensure_cards(resolved, seed, resolved.exp.conditions)
        for cond in resolved.exp.conditions:
            rd = run_dir(resolved, cond, seed)
            if is_done(rd):
                log.info("skip %s (metrics.json exists)", rd.name)
            else:
                train_run(resolved, cond, seed)
                eval_run(resolved, cond, seed)
            done.append(rd.name)
    return done
