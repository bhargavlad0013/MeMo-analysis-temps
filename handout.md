# Handout — "Index, don't join"

One-file briefing for anyone picking up this project cold: a new Claude Code session, a Claude chat analysing the
report, or the author coming back after a break. Last updated 2026-12-05, after the last queued v3 run (every v3 tiny point has 3 seeds).

The full results with context are in **`index_not_join_report.pdf`** (project root). Numbers in this file are
copied from generated tables (`results/tables/**/*.md`). If the two ever disagree, the PDF and the tables win.

---

## 1. The question in one paragraph

A **memory model** is a small language model fine-tuned to store facts in its weights. A **reasoner** answers
multi-step questions by asking the memory one-step questions. The MeMo paper (`2605.15156v2.pdf`, kept local and
not committed) trains its memory partly on expensive **cross-document ("join") data**: precomputed answers to
combined questions. This project asks whether you can skip that. Instead you train the memory to know every fact
**forwards and backwards** (an **index**, as in a database) and let the reasoner combine lookups at query time.
The comparison is made at a **matched training budget**. Title: *Index, don't join.*

## 2. Setup (what every experiment shares)

- **World**: a fictional database generated from code, so every answer is known exactly and there is no
  pretraining contamination. It has people, cities, companies, universities, instruments and countries, linked by
  relations such as `works_at`, `born_in`, `studied_at`, `plays` and `mentor`. Three sizes:
  - `smoke`: 30 people
  - `tiny`: 300 people, about 1,900 facts (the main world)
  - `small`: 1,500 people
- **Memory**: SmolLM2-135M, full fine-tune in fp16, trained on an RTX 2050 laptop GPU with 4 GB.
- **Training cards** (one card = one training text):
  - *forward*: one fact, asked from the subject.
  - *backward*: one value with **all** its subjects, as a list.
  - *join*: the answer to a whole multi-step question, precomputed.
  - Cards use training wordings (template set A). Test questions and probes use a **disjoint** set of wordings
    (set B), so the memory has to transfer to wordings it never saw.
- **Conditions**:
  - `F`: forward cards only.
  - `F+B`: the index (forward + backward).
  - `F+J`: forward + uniformly sampled joins.
  - `F+J_oracle`: forward + joins for exactly the test compositions. This is an unrealistic upper bound.
  - `F+B+J`: the index plus joins on top.
- **Budget**: training tokens per epoch, matched across conditions to within ±2%.
  - **ΔB** = the cost of the backward cards, i.e. the price of completing the index.
  - In v3, **m** says how many ΔB a condition spends on joins.
- **Question types**:
  - `chain2`, `chain3`: follow 2 or 3 forward links.
  - `intersect`: people with two properties at once (two backward lists, then their overlap).
  - `shared`: who else shares a value with X (a forward lookup, a backward list, minus X).
  - `compare`.
  - List answers are scored by **exact set** (exactly the right names, no more, no fewer).
- **Reasoners**:
  - *gold plan* (oracle): runs the true sequence of lookups.
  - *filter plan*: fetches one list and checks each name.
  - *direct*: asks the whole question in one go. This is the only way joins can be used.
  - The "best reasoner" is chosen per cell, on the seed mean.

## 3. History: three rounds

| round | what | outcome |
| --- | --- | --- |
| v1 kill test (Nov 27–28) | 4 conditions × 2 seeds, tiny, budget = B1 | Index ahead, but training was confounded: early stopping watched forward facts only, so backward and join cards were under-trained. All accuracies were low. |
| v2 kill test (Dec 3) | Early stopping on every card kind; 512-token list decoding; filter plans; error model v2 | Index ahead of the best join condition on set questions (H1 holds). The H2 and H3 counter-criteria were met; H2 was confounded by unequal epochs. |
| v3 (Dec 3–5, spec `SPEC_v3_TMLR.md`) | Budget multiplier m = 1, 2, 4 for F+J, F+J_oracle, F+B+J; equal-epoch control; counting analysis on 3 world sizes; smoke world | See §4 |

v1/v2 pre-registered hypotheses (`docs/hypotheses.md`): H1 substitution on set questions, H2 chains don't need
joins, H3 long lists are harder, H4 a simple error model predicts accuracy. v3 hypotheses (`docs/hypotheses_v3.md`,
frozen before any v3 run): H5–H10. In the hypothesis tables, "counter-criterion met = no" means the hypothesis
survived.

## 4. Main results (v3, tiny world, best reasoner, % exact, mean over 3 seeds [range])

| condition | m | intersect | shared | join coverage of test compositions |
| --- | --- | --- | --- | --- |
| F+B (index) | 1 | 46.3 [42.5, 52.5] | 69.8 [51.0, 99.0] | — |
| F+J | 1 | 18.3 | 9.0 | 19% |
| F+J | 2 | 37.3 | 23.8 | 37% |
| F+J | 4 | 61.0 [43.0, 72.0] | 42.0 [23.0, 59.5] | 77% |
| F+J_oracle | 2 | 57.0 | 57.3 | 100% |
| F+J_oracle | 4 | 81.0 [79.0, 83.5] | 75.7 [72.5, 81.0] | 100% |
| F+B+J | 2 | 60.8 [33.5, 96.0] | 71.5 | 19% |
| F+B+J | 4 | 62.8 [45.5, 79.5] | 83.7 | 57% |

### Hypothesis verdicts

| hyp. | claim | verdict |
| --- | --- | --- |
| H5 (C1) | F+J needs m ≥ 4 to reach the index | **holds**: not reached at m = 2 or m = 4. Trained m\* on tiny is **> 4** |
| H6 (C1) | joins are best spent on top of the index | **holds**: F+B+J ≥ F+J at m = 2 and m = 4; intersect at m = 4 is a tie |
| H7 (C2) | join cost / index cost grows with world size | **counting half holds**: m for 90% coverage is 3.0 / 4.7 / 7.8 on smoke / tiny / small. The trained half is undecided (no finite trained m\*) |
| H8 (C3) | richer backward wordings close the phrasing gap | **not testable**: F+B_rich as specified equals F+B (decision 23) |
| H9 (ctrl) | chains don't need backward cards (equal epochs) | **holds**: F trained 6 epochs scores chain2 99.2 and chain3 100, vs F+B 94.8 and 96.8 |
| H10 (C4) | ordering survives real facts | **not run** (Phase C needs the author's go-ahead) |

### The five things to know

1. **Matching the index with uniform joins takes nearly every join there is.** On tiny, all join-able
   compositions together cost only 5.2 ΔB. At 4 ΔB, joins win on intersect and lose badly on shared. m = 8 cannot
   be built on tiny, and m = 4 cannot be built on smoke (pool 3.3 ΔB).
2. **One seed per point gave two wrong conclusions.** On Dec 4, with seed 0 alone, the crossover read m\* = 4 and
   H6 read as failed. Three seeds reversed both (decision 26). Seed spread on the index side is tens of points.
3. **The biggest source of spread is phrasing transfer, and it is decided by seed.** Whether backward lists are
   recalled under the unseen test wordings varies from run to run. One F+B+J seed recalls them almost perfectly
   and scores 96 on intersect; the other two score 33.5 and 53. All 200 shared test questions go through one list
   (`works_at`), so shared accuracy hangs on one or two wordings of that list.
4. **Joins scale worse through answer length, not combination count.** Compositions per fact are flat (about 2).
   Tokens per join answer grow from 44 to 59 to 92 (smoke, tiny, small), because popular values gather more
   subjects in bigger worlds. The index's cost per fact stays flat (about 24–27 tokens).
5. **Coverage is not enough.** F+J_oracle covers every test composition at m = 2 but scores only about 57. A
   trained join is not reliably answerable in a new wording; at m = 4 it does better, for reasons not examined.

## 5. What is NOT done (and why)

The laptop queue in `SPEC_v3_TMLR.md` is finished. What remains needs a decision from the author, more compute,
or both:

| open item | why not done | cost |
| --- | --- | --- |
| A point at the full join pool on tiny (m ≈ 5) to bracket m\* | new configuration; the spec's m = 8 is impossible | 1–3 laptop runs, ~40 min each |
| Trained C2 on the `small` world | about 5× tiny per run | Kaggle/Colab via `notebooks/remote_run.ipynb` |
| C3: F+B_rich with *new* backward training wordings | the spec's definition equals F+B; new wordings are a new condition | a few laptop runs |
| Shared questions spread over relations | changes the test set, so it is a new experiment | generator change + reruns |
| 5 seeds instead of 3 on the index side | spread is larger than the effects | ~40 min per run |
| Phase C (2WikiMultiHopQA gold triples, H10) and the MeMo real-data plan (`realdata/`) | the spec says not to start without being asked | days |
| LLM reasoner; a reasoner that picks plan vs. direct per question | new components; not to be started without being asked | — |

## 6. Where things are

| path | what |
| --- | --- |
| `index_not_join_report.pdf` | the report (always rebuilt by `ixmem latex`) |
| `docs/STATUS.md` | one-page status and the author's open decisions |
| `docs/decisions.md` | dated log of every design choice (entries 1–26) |
| `docs/hypotheses.md`, `docs/hypotheses_v3.md` | pre-registered hypotheses (never edited after runs) |
| `docs/lab_notebook.md` | what happened each day |
| `docs/explainer.md` | plain-language guide to every experiment and how to read each figure |
| `docs/experiment_timings.md` | start/end time of every job |
| `SPEC.md`, `SPEC_v3_TMLR.md` | the original plan and the v3 plan |
| `CLAUDE.md` | standing rules (hardware, research integrity, style) |
| `configs/` | world, model, experiment and queue YAMLs |
| `src/ixmem/` | code: `world/`, `questions/`, `cards/`, `memory/`, `reasoner/`, `eval/`, `report/`, `cli.py`, `queue.py` |
| `results/runs/<run>/` | per-run `metrics.json`, `config.json`, `train_log.jsonl` (model weights and predictions stay local) |
| `results/tables/`, `results/figures/` | generated by `ixmem report` |
| `latex/` | `report.tex` (prose), `v3.tex`, `findings_*.tex`, `generated/` (macros and tables) |
| `paper/main.md` | TMLR-shaped paper skeleton (not final prose) |
| `realdata/` | plan for the MeMo real-data finding (not run) |

## 7. How to run things

The environment is `.venv`. `uv` is not on PATH on the laptop, so call Python directly:

```bash
.venv/Scripts/python.exe -m ixmem.cli --help
.venv/Scripts/python.exe -m pytest -q -m "not slow"          # 83 fast tests
.venv/Scripts/python.exe -m ixmem.cli queue --plan configs/queue/v3.yaml --until 09:00 --dry-run
bash scripts/overnight_v3.sh 09:00     # snapshot code, run queue, analyze-cost, report, paper, latex, commit
.venv/Scripts/python.exe -m ixmem.cli report && .venv/Scripts/python.exe -m ixmem.cli latex
```

- **Per run on tiny**: 30–65 min of training plus about 2 min of evaluation. An epoch takes 290–400 s, depending
  on what else is open (close browsers and chat apps: low RAM and VRAM made one run 3× slower).
- **The queue is resumable**: jobs whose `metrics.json` exists are skipped.
- **The laptop must not sleep during runs.** On Dec 5 the queue died at 07:14 when the laptop went to sleep and
  logged out.
- **Disk**: each run keeps a 269 MB checkpoint locally. Keep at least 10 GB free.

## 8. Rules that matter most (from `CLAUDE.md`)

- Results come only from `results/runs/*`, written by code. Never edit a number by hand. Report prose uses only
  generated macros.
- Never edit pre-registered hypotheses after a run; add a dated entry to `docs/decisions.md` instead.
- If a result looks too good or too bad, suspect a bug first: check leakage, scoring and seeds.
- Test wordings and compositions must never leak into training cards; the leakage tests must pass.
- Never add a citation that is not in `refs.bib`. Do not commit the MeMo PDF.
- After any change that affects the report, run `ixmem latex` and commit the PDF.
- Sync: commit here, then `git pull "<this folder>" main` inside the GitHub Desktop copy; the author pushes.

## 9. Suggested questions for an analysis chat

1. Is "matching the index needs nearly the whole join pool" a strong enough C1 result, or does the paper need the
   m ≈ 5 point?
2. Given the seed spread, are 3 seeds acceptable for TMLR, or should the index-side cells get 5?
3. Is C3 (phrasing transfer) now the more interesting paper, given that phrasing decides most of the variance?
4. Is trained C2 on `small` worth a remote run, or is the counting analysis enough for C2?
5. Should shared questions be spread over relations before any further runs?
