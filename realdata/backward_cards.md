# Real data, finding 3: backward cards from documents (plan, no runs)

**Status:** plan only (SPEC.md M10). Nothing here has been run.

## Idea

On the fictional world, backward cards ("Born in Pune: Riya Sen, Kabir Das, Rao Mehta") are written straight
from the fact table. On real documents there is no fact table, so we must (1) extract facts, (2) normalize
entities, (3) invert the facts into backward lists, and (4) train on them with the same budget rules. The cost
grows with the number of facts, not with pairs of facts, which is the point of the "index, don't join" idea.

## Pipeline

1. **Extraction.** For each paragraph, a generator model emits (subject, relation, object) triples with the
   source span. Count generator calls (the `generator_calls` column already exists in `budget.json`).
2. **Normalization.** Cluster entity strings (case/punctuation normalization, then alias merging by exact
   match on a canonical form; no fuzzy matching in the first version) and relation strings (map to a small
   inventory, or keep the generator's phrase and group by exact normalized match).
3. **Inversion.** For each (relation, object) with ≥ 2 subjects, write backward cards in the A templates' style
   (statement and QA forms), subjects in a fixed sorted order; keep long lists whole and log them, as here.
4. **Forward cards** from the same triples, so F and F+B conditions can be compared on real data.
5. **Budget matching** against MeMo-style cross-document pairs (finding 1's `question` and `auto-*` groupings)
   on training tokens, exactly as `cards/budget.py` does.
6. **Reasoner.** The LLM reasoner (`src/ixmem/reasoner/llm_api.py`) decomposes each question into single-hop
   forward/backward queries against the memory; the oracle reasoner is unavailable on real data (no gold plans),
   so the error model is fitted from probes on held-out extracted facts.

## Risks to measure, not assume

- Extraction recall: a missing triple is a missing list member (shows up as `bwd_missing`).
- Entity normalization errors split or merge lists (show up as `bwd_missing` / `bwd_extra`).
- Relation granularity: too fine gives one-element lists (no gain over forward cards); too coarse gives huge
  lists (hurts p_i, per H3).
