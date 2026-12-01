"""Run ids and run folders. run_id = <exp>_<condition>_<model>_s<seed>_<confighash8>."""

from __future__ import annotations

from pathlib import Path

from ixmem.config import ResolvedExp
from ixmem.utils.io import canonical_json, sha256_hex


def config_hash(resolved: ResolvedExp, n: int = 8) -> str:
    return sha256_hex(canonical_json(resolved.hash_payload()))[:n]


def make_run_id(resolved: ResolvedExp, condition: str, seed: int) -> str:
    return f"{resolved.exp.name}_{condition}_{resolved.model.name}_s{seed}_{config_hash(resolved)}"


def run_dir(resolved: ResolvedExp, condition: str, seed: int) -> Path:
    return Path(resolved.exp.results_dir) / make_run_id(resolved, condition, seed)


def is_done(path: Path) -> bool:
    """A run counts as done only when its metrics.json exists (written last, by code)."""
    return (path / "metrics.json").is_file()
