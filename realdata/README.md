# Real data, finding 1: question-derived vs automatic grouping (plan, no runs)

**Status:** plan only (SPEC.md M10). Nothing here has been run.

## Question

MeMo [@memo] trains its memory model on "reflection" QA pairs made by a five-step generator pipeline.
Step 5 (*cross-document synthesis*, §4.1 / Algorithm 1 of the paper) runs over **pre-defined document groups**
G = {G_1, …, G_R} of topically related chunks; the paper says such groups "arise naturally, for example, when a
large document is segmented into chunks … or from human-provided labels". On a multi-hop QA benchmark, the
natural way to obtain groups is from the benchmark's own questions (the supporting paragraphs of each
question). That is **question-derived grouping**: the training data is shaped by the test questions.

Finding 1 asks: how much of MeMo's cross-document gain survives when the groups are built **automatically**,
without looking at any question?

## Where the grouping lives

Per SPEC.md, MeMo's grouping is implemented in
`data_synthesis_pipeline/generate_crossdoc_entity_combination_cache.py` in
[github.com/arunv3rma/MeMo](https://github.com/arunv3rma/MeMo).
**TODO (first step):** read that file and record here, with line references, exactly how groups are formed
for MuSiQue (which fields it reads, whether it touches question text or supporting-fact annotations, and how
many groups/documents result). Do not describe it from memory.

## Plan

1. **Data.** MuSiQue (answerable subset), its paragraph pool as the corpus D. Keep the official dev split as
   the test set; never tune on it.
2. **Rebuild steps 1–4** of MeMo's pipeline with a fixed open generator model (same prompts as the released
   code), so that only step 5's grouping differs between conditions.
3. **Grouping conditions for step 5** (all matched on generated training tokens, as in this repo's budgets):
   - `question` — MeMo's question-derived groups (reproduction; a labelled upper bound in the sense of
     `F+J_oracle` here).
   - `auto-entity` — group paragraphs that share a named entity (string match after normalization), capped
     group size.
   - `auto-embed` — k-nearest-neighbour groups from a fixed sentence-embedding model.
   - `none` — skip step 5 (forward-only analogue).
   - `backward` — replace step 5 with backward cards built from extracted facts (see `backward_cards.md`).
4. **Report** coverage (share of test questions whose supporting paragraphs fall inside one group), generator
   calls and training tokens per condition, then accuracy with the same executive model and multi-turn
   protocol as MeMo.
5. **Leakage checks** as in SPEC.md §4.6: no test question text in any training pair; automatic groupings
   must not import anything that reads questions (structural test, like `tests/test_leakage.py`).

## Code plan

`src/ixmem/realdata/` (new): `musique.py` (loader, streaming), `grouping.py` (the four grouping policies;
must not import question loaders), `generator.py` (API/local generator behind one interface, calls counted).
Reuse `cards/budget.py` for token matching and `eval/score.py` for scoring.
