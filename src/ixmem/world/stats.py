"""World statistics: counts, facts per relation, backward list lengths and histograms."""

from __future__ import annotations

from collections import Counter
from typing import Any

from ixmem.world.schema import BACKWARD_RELATIONS

DEFAULT_BINS = (1, 2, 4, 8, 16)


def bin_label(n: int, bins: tuple[int, ...] | list[int] = DEFAULT_BINS) -> str:
    """Label of the list-length bin containing n, e.g. bins (1,2,4,8,16) -> '1','2-3','4-7','8-15','16+'."""
    edges = list(bins)
    for i, lo in enumerate(edges):
        hi = edges[i + 1] - 1 if i + 1 < len(edges) else None
        if hi is None and n >= lo:
            return f"{lo}+"
        if hi is not None and lo <= n <= hi:
            return str(lo) if lo == hi else f"{lo}-{hi}"
    raise ValueError(f"list length {n} below first bin {edges[0]}")


def bin_labels(bins: tuple[int, ...] | list[int] = DEFAULT_BINS) -> list[str]:
    edges = list(bins)
    out = []
    for i, lo in enumerate(edges):
        if i + 1 < len(edges):
            hi = edges[i + 1] - 1
            out.append(str(lo) if lo == hi else f"{lo}-{hi}")
        else:
            out.append(f"{lo}+")
    return out


def list_lengths(facts: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """relation -> value -> number of subjects with that value (backward relations only)."""
    out: dict[str, Counter] = {r: Counter() for r in BACKWARD_RELATIONS}
    for f in facts:
        if f["relation"] in out:
            out[f["relation"]][f["object"]] += 1
    return {r: dict(sorted(c.items())) for r, c in out.items()}


def world_stats(entities: list[dict[str, Any]], facts: list[dict[str, Any]]) -> dict[str, Any]:
    lengths = list_lengths(facts)
    hist = {
        r: dict(Counter(bin_label(n) for n in by_val.values()).most_common()) for r, by_val in lengths.items()
    }
    return {
        "entity_counts": dict(Counter(e["type"] for e in entities)),
        "fact_counts": dict(Counter(f["relation"] for f in facts)),
        "n_entities": len(entities),
        "n_facts": len(facts),
        "list_lengths": lengths,
        "list_length_histogram": hist,
        "max_list_length": {r: max(v.values()) if v else 0 for r, v in lengths.items()},
    }
