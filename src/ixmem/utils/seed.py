"""All randomness flows from one config seed. Sub-streams are derived by name so that adding a
new consumer never shifts the random numbers of an existing one."""

from __future__ import annotations

import hashlib
import random

import numpy as np


def derive_seed(seed: int, *names: str | int) -> int:
    """Stable 32-bit seed for a named sub-stream, e.g. derive_seed(7, 'world', 'mentor')."""
    key = ":".join([str(seed), *map(str, names)])
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:4], "little")


def rng(seed: int, *names: str | int) -> random.Random:
    return random.Random(derive_seed(seed, *names))


def np_rng(seed: int, *names: str | int) -> np.random.Generator:
    return np.random.default_rng(derive_seed(seed, *names))


def seed_everything(seed: int) -> None:
    """Seed python, numpy and torch (if installed) global generators."""
    random.seed(seed)
    np.random.seed(seed % (2**32))
    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:  # pragma: no cover
        pass
