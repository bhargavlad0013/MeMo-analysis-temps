"""Shared test fixtures. Tests run on CPU; generated data goes to pytest tmp dirs."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _chdir_root(monkeypatch):
    """Config paths are repo-relative, so tests run from the repo root."""
    monkeypatch.chdir(ROOT)
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
