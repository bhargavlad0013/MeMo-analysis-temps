"""Parse memory outputs into entity ids: normalize names, split lists on commas and "and", exact match."""

from __future__ import annotations

import re
from typing import Any

from ixmem.world.schema import YEAR

UNKNOWN_PREFIX = "UNK:"
_SPLIT = re.compile(r",|\band\b", flags=re.IGNORECASE)
_YEAR = re.compile(r"\b(\d{4})\b")


def normalize_name(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class NameIndex:
    """normalized name -> id, per entity type and globally (names are globally unique)."""

    def __init__(self, entities: list[dict[str, Any]] | dict[str, dict[str, Any]]):
        ents = entities.values() if isinstance(entities, dict) else entities
        self.by_type: dict[str, dict[str, str]] = {}
        self.all: dict[str, str] = {}
        for e in ents:
            key = normalize_name(e["name"])
            self.by_type.setdefault(e["type"], {})[key] = e["id"]
            self.all[key] = e["id"]

    def lookup(self, text: str, etype: str | None = None) -> str:
        key = normalize_name(text)
        if etype and key in self.by_type.get(etype, {}):
            return self.by_type[etype][key]
        return self.all.get(key, UNKNOWN_PREFIX + key)


def first_line(raw: str) -> str:
    return raw.strip().split("\n", 1)[0] if raw else ""


def split_list(raw: str) -> list[str]:
    """Split on commas and the word 'and'; drop empties and duplicates (order kept)."""
    seen, out = set(), []
    for part in _SPLIT.split(first_line(raw)):
        p = part.strip().strip(".").strip()
        if p and normalize_name(p) not in seen:
            seen.add(normalize_name(p))
            out.append(p)
    return out


def parse_answer(raw: str, answer_type: str, index: NameIndex, is_set: bool) -> list[str]:
    """Return entity ids (or year strings). Unknown names become 'UNK:<normalized>'."""
    if answer_type == YEAR:
        items = _YEAR.findall(first_line(raw))
    else:
        items = [index.lookup(p, answer_type) for p in split_list(raw)]
        items = [x for x in items if x != UNKNOWN_PREFIX]  # empty after normalization
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out if is_set else out[:1]
