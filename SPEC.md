# SPEC.md — Index, don't join: foundations build

This spec tells Claude Code what to build first. The goal is a working, tested research harness
plus a rough paper draft that fills itself from results. It is not the final study.

Read `CLAUDE.md` first. Build milestones in the order of §6. Each has a done-check.

---

## 1. The study in five sentences

1. A small **memory** model is fine-tuned on training **cards** written from a corpus of facts.
2. A **reasoner** answers multi-step questions by asking the memory short sub-questions.
3. Cards come in three kinds: **forward** ("Rao was born in Pune"), **backward** ("Born in Pune: Riya, Kabir, Rao")
   and **join** (cross-document: "Riya's mentor, Rao, was born in Pune").
4. Joins are expensive (they grow with pairs of facts); forward and backward cards grow with the number of facts.
5. Question: at matched training budget, do forward + backward cards plus a reasoner match join cards, and does a
   simple error model (accuracy ≈ p_f^a · p_i^b) predict where they don't?

This build covers **finding 2 (substitution)** on a fictional world, plus the error model. Findings 1 and 3 (real
data, MeMo comparison) get stubs only (§6, M10).

---

## 2. Design decisions already made

| Decision | Choice | Why |
| --- | --- | --- |
| Corpus | Fictional world generated from code | Every fact and every answer is known exactly; no pretraining contamination |
| Memory model | `HuggingFaceTB/SmolLM2-135M` full fine-tune (default) | Fits 4 GB VRAM with fp16, gradient checkpointing and small batches |
| Memory alternatives | `SmolLM2-360M` + LoRA; `Qwen2.5-0.5B` + LoRA (remote only); tiny GPT-2 from scratch (CPU smoke tests) | Same code, different config |
| Primary reasoner | **Oracle planner**: executes each question's ground-truth plan by querying the memory | Separates "memory forgot" from "reasoner asked badly"; needs no GPU |
| Secondary reasoner | LLM via API behind the same interface (stub in this build) | Added once the oracle results exist |
| Card vs query phrasing | Disjoint template sets: train templates A, query/test templates B | Tests real recall, not string matching |
| Budget unit | Training tokens per epoch, counted with the memory's tokenizer | Fair comparison between conditions; cards and generator calls also reported |
| Decoding | Greedy, batched, `max_new_tokens` 16 (single answers) or 96 (lists) | Deterministic |

---

## 3. Repository layout

```
index-not-join/
  CLAUDE.md  SPEC.md  README.md  pyproject.toml  .gitignore
  configs/
    world/{smoke,tiny,small}.yaml
    model/{gpt2_scratch,smollm_135m,smollm_360m_lora,qwen_05b_lora}.yaml
    exp/{smoke,killtest,grid}.yaml
  src/ixmem/
    cli.py                      # typer app: world, cards, questions, train, eval, run, report, paper
    config.py                   # pydantic models for every YAML
    world/{schema.py,names.py,generate.py,stats.py}
    cards/{templates.py,forward.py,backward.py,join.py,budget.py,build.py}
    questions/{types.py,plans.py,generate.py}
    memory/{model.py,train.py,infer.py}
    reasoner/{base.py,oracle.py,llm_api.py}
    eval/{parse.py,score.py,probes.py,error_model.py,aggregate.py}
    report/{figures.py,tables.py,paper_fill.py}
    utils/{seed.py,io.py,runs.py,hw.py}
  scripts/check_hw.py
  tests/  (see §7)
  data/        # generated, gitignored
  results/runs/<run_id>/  # gitignored except summary files
  results/summary.csv
  docs/{hypotheses.md,decisions.md,lab_notebook.md}
  paper/{main.md,refs.bib,figures/,tables/}
  notebooks/remote_run.ipynb
```

`run_id` = `<exp>_<condition>_<model>_s<seed>_<confighash8>`.

---

## 4. Components

### 4.1 World (`ixmem world`)

Entity types and relations. Sizes are for `tiny.yaml`; `smoke.yaml` is ~10x smaller, `small.yaml` ~5x larger.

| Entity | Count (tiny) |
| --- | --- |
| Person | 300 |
| City | 40 |
| Company | 30 |
| University | 15 |
| Instrument | 12 |
| Country | 8 |

| Relation | Subject → Object | Cardinality | Value popularity |
| --- | --- | --- | --- |
| born_in | Person → City | one | Zipf (s configurable, default 1.1) |
| works_at | Person → Company | one | Zipf |
| studied_at | Person → University | one | Zipf |
| plays | Person → Instrument | one | Zipf |
| mentor | Person → Person | one (no self, no cycles of length 2) | uniform |
| birth_year | Person → int 1950–2005 | one | uniform; ties allowed, but compare questions only use pairs with different years |
| headquartered_in | Company → City | one | Zipf |
| founded_year | Company → int | one | uniform |
| in_country | City → Country | one | uniform |

Requirements:
- Names: generated from syllables (`names.py`), unique, 2 to 3 tokens each with the SmolLM tokenizer, never equal
  to a real common name list (ship a small blocklist). Persons have first + last name.
- Zipf popularity is the knob behind error-model prediction 2 (long backward lists are harder). Record each
  value's list length.
- Output: `data/<world>/facts.jsonl` with `{id, subject, relation, object, subject_type, object_type}` and
  `data/<world>/entities.jsonl`. Also `stats.json`: counts, list-length histogram per relation.
- Deterministic from `seed`.

### 4.2 Cards (`ixmem cards`)

Templates live in `cards/templates.py` as two disjoint sets per relation: **A** (training) and **B** (queries and
tests). At least 4 templates in A and 2 in B per relation, in both statement and QA form.

- **Forward cards**: one per fact × each A template. Statement: "Rao Mehta was born in Pune." QA:
  "Q: Where was Rao Mehta born? A: Pune".
- **Backward cards**: one per (relation, value) × each A template, listing all subjects in a fixed sorted order.
  "Q: Who was born in Pune? A: Riya Sen, Kabir Das, Rao Mehta". Only for relations with shared values
  (born_in, works_at, studied_at, plays, headquartered_in). If a list exceeds `max_list_len` (default 40), keep it
  whole but log a warning: long lists are part of the study, not a bug.
- **Join cards**, two kinds:
  - chain joins: s –r1→ x –r2→ y, e.g. "Q: Where was Rao Mehta's mentor born? A: Pune".
  - intersection joins: {s : r1(s)=a ∧ r2(s)=b}, e.g. "Q: Who was born in Pune and plays the violin? A: Riya Sen".
  - Sampling policy `uniform` (default): sample compositions uniformly from all valid ones, seeded, until the
    budget is filled. Policy `oracle`: exactly the test-question compositions. **Oracle is a labelled upper
    bound that mimics question-derived grouping; never report it as a real method.**
  - Record `coverage` = share of test questions whose composition appears in the join set.
- **Conditions** (`budget.py`):

  | Condition | Cards | Budget |
  | --- | --- | --- |
  | F | forward | natural size; this sets the base budget B0 |
  | F+B | forward + backward | natural size B1 |
  | F+J | forward + joins | joins filled up to B1 tokens (matched to F+B) |
  | F+B+J | forward + backward + joins | backward plus joins up to B1 + ΔJ, reported separately |
  | F+J_oracle | forward + oracle joins | matched to B1; upper bound only |

  Matching is done on token count with the memory's tokenizer, within ±2%. Report tokens, card count and
  "generator calls" (= 0 for templates, kept as a column for the real-data phase).
- Output: `data/<world>/cards/<condition>_s<seed>.jsonl` with `{id, kind, text, source_fact_ids, composition_id}`
  and a `budget.json`.

### 4.3 Questions and plans (`ixmem questions`)

Each question has a type, a natural-language form (template set B), a gold answer (string or set), and a **plan**:
the list of memory calls that answers it. Plans are typed steps so the oracle can execute them.

| Type | Example | Plan | a (fwd) | b (bwd) |
| --- | --- | --- | --- | --- |
| fwd1 | Where was Rao born? | fwd(Rao, born_in) | 1 | 0 |
| bwd1 | Who was born in Pune? | bwd(born_in, Pune) | 0 | 1 |
| chain2 | Where was Rao's mentor born? | fwd(Rao, mentor) → fwd(·, born_in) | 2 | 0 |
| chain3 | Which country was Rao's mentor born in? | fwd → fwd → fwd(·, in_country) | 3 | 0 |
| intersect | Who was born in Pune and plays violin? | bwd(born_in, Pune) ∩ bwd(plays, violin) | 0 | 2 |
| shared | Who else works where Rao works? | fwd(Rao, works_at) → bwd(works_at, ·) minus Rao | 1 | 1 |
| compare | Who was born earlier, Rao or Riya? | fwd(Rao, birth_year), fwd(Riya, birth_year), compare | 2 | 0 |

- Sample N questions per type (default 200, `smoke` 20), seeded, with non-empty answers. For intersect, also keep
  answer-set size; prefer sizes 1 to 3.
- Split: `dev` (for early stopping and probe calibration) and `test`. Never tune on test.
- Plan steps: `Fwd(subject_ref, relation)`, `Bwd(relation, value_ref)`, `Intersect(i, j)`, `Minus(i, entity)`,
  `Compare(i, j, op)`, where `*_ref` is either a literal or the output of step i.
- Output: `data/<world>/questions/{dev,test}.jsonl`.

### 4.4 Memory model (`ixmem train`)

- Load per `configs/model/*.yaml`. Causal LM objective. For QA-form cards, loss on answer tokens only; for
  statement cards, loss on all tokens (config flag).
- Laptop defaults for SmolLM2-135M: seq len 96, micro-batch 16, grad accumulation 4, fp16 autocast +
  GradScaler (bf16 if supported), gradient checkpointing on, AdamW lr 3e-4, cosine, warmup 3%, weight decay 0.01.
- Epochs: up to 60 with early stopping on a **train-phrasing forward probe** (template A, dev facts). Stop when
  it reaches ≥ 95% or plateaus for 5 epochs. Log it, because "the memory never learned the facts" must be
  distinguishable from "it can't recall them under new phrasing".
- Streaming dataloader from JSONL, shuffled per epoch with the seed. Peak RAM under 5 GB.
- Save only the final checkpoint plus the best one by dev probe. Delete optimizer state after training to save disk.
- If CUDA runs out of memory, halve the micro-batch and double accumulation automatically, then log it.

### 4.5 Reasoners

`reasoner/base.py`:

```python
class Reasoner(Protocol):
    def answer(self, question: Question, memory: MemoryClient, max_turns: int) -> Trace: ...
```

`MemoryClient.ask(text) -> str` wraps batched greedy generation. `Trace` records every call: prompt, raw output,
parsed output, step index. Every eval writes traces to `predictions.jsonl`.

- **OracleReasoner** (build now): executes the gold plan. Each `Fwd`/`Bwd` step becomes a query using a template
  from set B. Set operations run in Python on the parsed lists. If a plan needs more calls than `max_turns`,
  it answers "unknown" (scored wrong).
- **DirectReasoner** (build now): asks the whole question to the memory in one call. This is the "no reasoner"
  baseline that join cards are meant to serve.
- **LLMReasoner** (stub): same interface, calls an API model with a `ask_memory` tool. Leave it `NotImplemented`
  with a clear docstring and a config schema. No API keys in the repo, ever.

### 4.6 Leakage rules (tested in `tests/test_leakage.py`)

1. Template sets A and B are disjoint as strings and as normalized forms (lowercase, punctuation removed).
2. No test question text appears inside any card.
3. Under the `uniform` policy, join compositions are sampled without reading the test file. Enforce it
   structurally: `join.py` is not allowed to import `questions`.
4. `dev` and `test` questions share no composition id.
5. Coverage is reported for every join condition.

### 4.7 Evaluation (`ixmem eval`)

- `parse.py`: normalize names; split lists on commas and "and"; map to entity ids by exact normalized match.
- `score.py`: single answers are exact match; set answers report exact-set match and F1. Primary metric:
  exact-set match for sets, exact match otherwise.
- `probes.py`: measure single-hop accuracy with template set B on test-side facts:
  - p_f per relation;
  - p_i per relation, binned by list length (1, 2–3, 4–7, 8–15, 16+), using exact-set match and F1.
- Per-run `metrics.json`: accuracy per question type × reasoner × max_turns, probes, budget, coverage,
  train time, peak VRAM.
- Failure attribution, from traces: for each wrong oracle answer, find the first wrong step and label it
  `fwd_wrong`, `bwd_missing`, `bwd_extra` or `set_op` (should be zero, which is a sanity check).

### 4.8 Error model (`eval/error_model.py`)

For each question type with a forward and b backward steps, predicted oracle accuracy =
Π over steps of the measured probe accuracy for that step's relation (and list-length bin for backward steps).
For intersect, use exact-set probe accuracy of each list. Compare predicted with observed per type and
condition; report absolute error and a scatter plot. Keep it simple; this is the first version, not the theory.

### 4.9 Experiments and reports

- `ixmem run --config configs/exp/killtest.yaml` runs world → cards → questions → train → eval for each
  condition × seed and skips runs whose `run_id` already has `metrics.json` (resumable).
- `ixmem report` aggregates into `results/summary.csv` and draws:
  - `killtest.png`: accuracy by condition (F, F+B, F+J, F+J_oracle) for chain2, intersect and shared, oracle
    reasoner, T = 4, with seed error bars;
  - `turns.png`: accuracy vs max_turns (1 to 4) per condition for intersect;
  - `probe_listlen.png`: p_i vs list length;
  - `error_model.png`: predicted vs observed.
- `ixmem paper` fills `paper/tables/*.md` and copies figures into `paper/figures/`.

---

## 5. Experiment configs

| Config | World | Model | Conditions | Seeds | Rough laptop time |
| --- | --- | --- | --- | --- | --- |
| smoke | smoke | gpt2_scratch (CPU OK) | F, F+B, F+J | 1 | minutes |
| killtest | tiny | smollm_135m | F, F+B, F+J, F+J_oracle | 2 | an overnight run; estimate, measure it |
| grid | small | smollm_360m_lora or qwen_05b_lora | all five | 3 | remote (Kaggle/Colab) |

All times are guesses until M6 measures them. Log real wall-clock and VRAM in every `metrics.json`.

---

## 6. Milestones (build in order)

**M0 — Skeleton.** `uv` project, package `ixmem`, typer CLI with stub commands, ruff, pytest, `.gitignore`,
`scripts/check_hw.py` (prints GPU name, VRAM, CUDA version, bf16 support, recommended model config).
*Done when:* `uv run pytest` passes on CPU and `uv run ixmem --help` lists all commands.

**M1 — World.** `world/*` per §4.1, plus `stats.py`.
*Done when:* same seed gives identical files; tests check counts, uniqueness, no self-mentors, Zipf list lengths.

**M2 — Cards and budgets.** `cards/*` per §4.2, including all five conditions and token matching.
*Done when:* budget tests pass (within ±2%), coverage is computed, and leakage rules 1 and 3 are enforced.

**M3 — Questions and plans.** `questions/*` per §4.3, plus a `KBMemory` that answers plan steps from the fact
table directly.
*Done when:* OracleReasoner over `KBMemory` scores 100% on every type. This proves plans and scoring are right
before any model is involved.

**M4 — Memory training.** `memory/*` per §4.4, OOM fallback, early stopping on the train-phrasing probe.
*Done when:* on `smoke` with gpt2_scratch on CPU, train-phrasing forward probe ≥ 90%; on `tiny` with
SmolLM2-135M on the laptop GPU, one F+B run finishes within 4 GB VRAM, with peak VRAM logged.

**M5 — Evaluation.** `reasoner/oracle.py`, `reasoner/direct.py`, `eval/*` per §4.7, traces and failure
attribution.
*Done when:* metrics and traces are written for the M4 run, failure labels add up to the wrong-answer count,
`set_op` failures are zero.

**M6 — Kill test.** `configs/exp/killtest.yaml`, resumable runner, `ixmem report`.
*Done when:* `killtest.png` and `summary.csv` exist and come only from run folders. Then stop and write a
dated entry in `docs/lab_notebook.md` describing what the figure shows. Do not interpret beyond the data.

**M7 — Error model.** §4.8 plus `error_model.png`.
*Done when:* predicted vs observed is reported for every question type and condition in the kill test.

**M8 — Paper skeleton.** `paper/main.md` (§8) and `ixmem paper` table filling.
*Done when:* running `ixmem paper` after M6 inserts real tables and figures, with nothing typed by hand.

**M9 — Remote runner.** `notebooks/remote_run.ipynb`: clone the repo, `uv sync`, run one experiment config,
zip `results/` for download. Works on a free Kaggle or Colab GPU.
*Done when:* the smoke config runs end to end in the notebook.

**M10 — Stubs for the next phase (no runs).**
- `reasoner/llm_api.py`: interface and config schema only.
- `realdata/README.md`: plan for finding 1 (rebuild MeMo step 5 on MuSiQue with question-derived vs automatic
  grouping). Note that MeMo's grouping lives in
  `data_synthesis_pipeline/generate_crossdoc_entity_combination_cache.py` in github.com/arunv3rma/MeMo.
- `realdata/backward_cards.md`: plan for finding 3 (extract facts from documents, invert into backward cards).

---

## 7. Tests (minimum set)

| File | Checks |
| --- | --- |
| test_world.py | determinism, counts, unique names, relation constraints, Zipf shape |
| test_templates.py | A and B disjoint, every relation has ≥ 4 A and ≥ 2 B templates |
| test_cards.py | forward/backward counts, backward lists complete and sorted, join validity |
| test_budget.py | conditions matched within ±2% tokens, budget.json correct |
| test_leakage.py | the five rules in §4.6 |
| test_plans.py | OracleReasoner + KBMemory = 100% on all types |
| test_parse_score.py | list parsing edge cases ("and", trailing comma, duplicates, unknown names), exact-set and F1 |
| test_runs.py | run_id stability, resumability, skip-if-done |
| test_smoke_e2e.py | full smoke pipeline on CPU in under ~5 minutes (mark `slow`) |

---

## 8. Paper skeleton (`paper/main.md`)

Create these sections with one or two sentences of intent each and `TODO` markers. Placeholders for numbers
are `{{table:killtest}}`-style tokens that `ixmem paper` replaces. Never write a number by hand.

1. **Abstract.** TODO after results.
2. **Introduction.** Trained memories need cross-document training data; it is quadratic; MeMo builds it from
   question-derived groups; databases build indexes and join at query time; our question; three findings.
3. **Related work.** Four short paragraphs: synthetic data for knowledge injection; limits of in-weight
   composition and the reversal curse; corpus-as-model systems; capacity. Cite only `refs.bib`.
4. **Setting.** Facts, the three card kinds, the reasoner, the turn budget, the cost measure.
5. **A simple error model.** The p_f^a · p_i^b prediction and the list-length prediction.
6. **Experiments.** World, conditions, budget matching, leakage controls, oracle vs direct reasoner.
7. **Results.** `{{fig:killtest}}`, `{{fig:turns}}`, `{{fig:probe_listlen}}`, `{{fig:error_model}}`, `{{table:summary}}`.
8. **Limitations.** Fictional world; oracle reasoner; small models; real data still to come.
9. **Next steps.** Finding 1 and 3 on real data.

`paper/refs.bib`: create entries only for these (arXiv IDs given; fill author and title fields from the arXiv
pages, do not guess): 2605.15156 (MeMo), 2409.07431 (EntiGraph), 2508.09494 (Active Reading), 2505.00979
(Synthesize-on-Graph), 2610.20086 (AFCS), 2411.16353 (two-hop latent reasoning), 2405.15071 (grokked
transformers), 2606.09338 (multi-hop composition bound by exposure), 2403.13799 (reverse training),
2404.05405 (knowledge capacity 3.3), 2506.06266 (Cartridges), 2605.30260 (How LoRA remembers),
2604.00715 (To memorize or to retrieve).

---

## 9. Docs to create at M0

- `docs/hypotheses.md`, written before any run and frozen after M6:
  - H1: on intersect and shared questions, F+B with the oracle reasoner reaches at least 80% of F+J_oracle
    accuracy at matched budget, and beats F+J (uniform).
  - H2: on chain questions, F and F+B are close; joins help only DirectReasoner.
  - H3: backward probe accuracy falls with list length.
  - H4: the error model predicts per-type oracle accuracy within 10 points.
  - For each: what result would count against it.
- `docs/decisions.md`: dated log of design choices and why (start with §2 of this spec).
- `docs/lab_notebook.md`: dated entries; what ran, what it showed, what's next.

---

## 10. Out of scope for this build

Real datasets, LLM reasoner runs, models above 0.5B, model merging, fuzzy-description questions, any claim
in the paper beyond the fictional-world results.
