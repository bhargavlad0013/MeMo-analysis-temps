# Lab notebook

Dated entries: what ran, what it showed, what's next. Results are quoted only from `results/runs/*`.

## 2026-11-27 — Foundations build started

- Read CLAUDE.md and SPEC.md. Hardware: NVIDIA GeForce RTX 2050 laptop GPU, 4 GB VRAM (`ixmem hw`).
- Started M0 (skeleton). Hypotheses written in `docs/hypotheses.md` before any run.

## 2026-11-27 — M0–M3 done; join coverage measured

- M0–M3 done-checks pass (`uv run pytest`: world determinism, budgets within ±2%, leakage rules 1–5,
  OracleReasoner + KBMemory = 100% on every question type for smoke and tiny).
- Tiny world budgets (seed 0, SmolLM2 tokenizer, `data/tiny/cards/.../budget_s0.json`): B0 = 211,056 tokens
  (forward), B1 = 256,871 (forward + backward). Backward cards add only 22% on top of B0 (18% of B1; corrected 2026-12-01 from "18% to B0"), so the join budget at
  matched B1 is ~46k tokens. With all 8 A templates per join composition, oracle joins could cover only 11.9% of
  join-able test compositions; with 1 template per form (the default, see decisions.md #6) 47.4%.
- Seven backward lists exceed `max_list_len` 40 (longest: 101 subjects for one instrument); kept whole.
- bwd1 has only 102 distinct compositions in tiny, so all go to test and bwd1 has no dev questions.

## 2026-11-27 — M4: training measured on the laptop

- Smoke, gpt2_scratch, CPU, F+B seed 0: train-phrasing forward probe 95.9% after 9 epochs, 146 s.
- Tiny, SmolLM2-135M, RTX 2050 (4 GB), bf16, F+B seed 0 (`results/runs/killtest_F+B_smollm135m_s0_9550ba3d`):
  stopped at target after 3 epochs (probe 29.0% → 87.3% → 96.4%), 985 s training, peak VRAM 2.90 GB, no OOM.
  Epoch time 249–419 s (the slow epoch overlapped a CPU job).
- Estimate for the kill test (8 runs): ~18–25 min per run if early stopping hits at epoch 3–4, so ~2.5–3.3 h in
  total. Run seed by seed (`ixmem run --seed N`) to keep each job under the 2–3 h unsupervised limit.

## 2026-11-27 — M5: evaluation of the M4 run

- `metrics.json` and `predictions.jsonl` written for killtest F+B seed 0. Eval took 113 s on GPU (3,736 memory
  queries, peak 0.46 GB).
- Failure labels add up to the wrong-answer count at every T (T=1: 1074, T=2: 636, T=3: 447, T=4: 447);
  `set_op` = 0 at every T (sanity check passed). At T=4: 376 bwd_missing, 57 fwd_wrong, 14 bwd_extra.
- Bug found and fixed while checking: probe truncation counts were always 0 (flags were read from the cache
  wrapper, which has none). Accuracies were unaffected; the run was re-evaluated after the fix.
- Numbers for this one run (descriptive; one condition, one seed; no comparison yet): oracle T=4 accuracy
  chain2 90.0%, chain3 94.5%, intersect 13.5%, shared 18.0%; direct reasoner chain2 5.0%, intersect 3.5%.
  p_f 96.9% (train phrasing A) vs 93.4% (query phrasing B). p_i (exact-set, B) by list length: 1: 67%,
  2–3: 61%, 4–7: 50%, 8–15: 31%, 16+: 10%. Error model MAE over types: 3.6 points.

## 2026-11-27 — M6: kill test complete (tiny world, SmolLM2-135M, 4 conditions x 2 seeds)

What ran: `ixmem run -c configs/exp/killtest.yaml --seed 0`, then `--seed 1` (8 runs, config hash 9550ba3d).
Wall clock 06:52–07:35 (seed 0, 3 new runs) and 07:35–08:30 (seed 1, 4 runs); per run 592–1108 s training,
15–62 s eval, peak VRAM 2.40–3.02 GB, no OOM. Every run stopped at the train-phrasing target (≥ 95%) after
3 epochs, except F+J_oracle seed 1 (4 epochs). An earlier attempt at seed 0 crashed at model build (a code
bug I introduced and fixed in commit 29756a6, see `results/logs/killtest_s0_failed_attempt1.log`); no run
was trained by the broken code.

What `results/figures/killtest/killtest.png` shows (oracle reasoner, T = 4, mean over 2 seeds, [min, max]),
numbers from `results/tables/killtest/killtest.md`:

- chain2: F 94.0 [93.0, 95.0], F+B 90.8 [90.0, 91.5], F+J 71.8 [51.0, 92.5], F+J_oracle 91.3 [90.5, 92.0].
- intersect: F 0.0, F+B 12.2 [11.0, 13.5], F+J 0.2, F+J_oracle 0.8.
- shared: F 0.0, F+B 16.8 [15.5, 18.0], F+J 0.2, F+J_oracle 0.5.
- With the direct reasoner (`killtest_direct.png`, `summary_direct.md`): chain2 F 3.0, F+B 3.8, F+J 21.0,
  F+J_oracle 28.7; intersect 0.0 / 3.0 / 3.8 / 6.2; shared 0.0 / 0.0 / 0.5 / 2.0.
- Absolute accuracy on intersect and shared is low in every condition; the best is F+B with the oracle reasoner.
- The wide F+J chain2 range comes from seed 1: that model's query-phrasing (B) forward probe is 74.3% overall
  versus 96.1% for seed 0, with mentor at 35% (B) versus 94% (train phrasing A). On the B template
  "Name the mentor that X had." it answered 0/50 correctly (35/50 on the other B template); 54 of its 65 wrong
  mentor answers name a different person. Other runs do not show this (F+J seed 0 mentor B: 98%). The cause is
  not established; it is one seed.

Checks against the pre-registered criteria in `docs/hypotheses.md` (computed by a script from the eight
`metrics.json` files; no hypothesis text was changed):

- **H1** (intersect, shared): F+B/oracle vs F+J_oracle with its best reasoner (direct in both types):
  12.2 vs 6.2 and 16.8 vs 2.0, so F+B reaches ≥ 80% of F+J_oracle. F+B/oracle vs F+J (best = direct): 12.2 vs
  3.8 and 16.8 vs 0.5; the seed ranges do not overlap. The criterion that would count against H1 is not met.
  Caveat recorded with the data: these are low absolute accuracies, and F+J_oracle covers 51.8% of join-able test
  compositions on average (47.4% seed 0, 56.1% seed 1, from budget.json), not all of them.
- **H2** (chains): |F − F+B| with the oracle reasoner is 3.2 (chain2) and 1.7 (chain3) points, ≤ 5. Joins raise
  direct-reasoner chain accuracy over F (chain2 3.0 → 21.0 / 28.7; chain3 0.0 → 20.2 / 34.2). Joins do not raise
  oracle-reasoner chain accuracy over F+B by more than 5 points (F+J_oracle − F+B: +0.5 chain2, +3.5 chain3).
  The criterion that would count against H2 is not met.
- **H3** (F+B, B probes, exact-set p_i by list length, mean of 2 seeds): 66.7, 60.9, 39.6, 18.8, 4.8 for bins 1,
  2–3, 4–7, 8–15, 16+; decreasing in both seeds. Not met: the counter-criterion. Pre-registered confound: in the
  16+ bin, 2 (seed 0) and 9 (seed 1) of 21 generations hit the 96-token cap.
- **H4**: mean absolute error over the 28 (type, condition) cells is 2.4 points; two cells exceed 10 points
  (compare in F+B: predicted 84.9 vs observed 97.0; compare in F+J: 86.5 vs 97.0); no type exceeds 10 in every
  condition. The counter-criterion is not met. Visible in the figure: the model under-predicts intersect for F+B
  (3.7 predicted vs 12.2 observed) and compare in all conditions.

Hypotheses are now frozen (SPEC §9). Next: M7 done-check below; everything else is in place for review.

## 2026-11-27 — M7: error model reported for every type and condition

`results/tables/killtest/error_model.md` and `results/figures/killtest/error_model.png` give predicted vs
observed oracle accuracy (T = 4) for all 7 question types x 4 conditions, plus per-condition MAE
(F 1.6, F+B 4.6, F+J 4.1, F+J_oracle 2.2 points). `ixmem paper` inserted all tables and figures into
`paper/main.filled.md` with no unfilled placeholders.

What's next (not run tonight): the `grid` config (remote), the LLM reasoner, real data (realdata/*.md).

## 2026-11-27 — M9: remote runner checked locally

- `notebooks/remote_run.ipynb` runs: clone → `pip install uv` → `uv sync` → `check_hw.py` → fast tests →
  `ixmem run --config {EXP}` → `ixmem report` → `ixmem paper` → zip `results/` (no checkpoints).
- The same command sequence ran end to end on a fresh `git clone` of this repo on the laptop GPU (smoke config:
  3 runs in 74 s). **Not yet verified on Kaggle/Colab** (no access from this session): set `REPO_URL` after
  pushing to GitHub and run the smoke config there once to complete the M9 done-check.
- M10 stubs exist: `src/ixmem/reasoner/llm_api.py` (interface + config schema, raises NotImplementedError),
  `realdata/README.md`, `realdata/backward_cards.md`.

## 2026-12-01 — LaTeX report and two extra analyses

- New `ixmem latex` command: regenerates `latex/generated/` (number macros, tables) from `results/runs/*`, copies
  figures and refs.bib into `latex/`, builds `latex/build/report.pdf` and copies it to
  `index_not_join_report.pdf` in the project root.
- New report tables (from `ixmem report`): `probes_A` (backward probe with training phrasing), `coverage_split`
  (accuracy on join-able test questions whose composition was / was not in the join set) and `hypotheses`
  (pre-registered counter-criteria computed from the metrics).
- What they show: with training phrasing, F+B's p_i for lists of 16+ subjects is 4.8% (mean of 2 seeds), so
  long lists are not memorised after 3 epochs regardless of phrasing. For F+J_oracle, direct accuracy on covered
  compositions is 40.8% (chain2) and 12.8% (intersect), versus 16.6% and 0.0% on uncovered ones.
- Consequence for the plan: early stopping on a forward-only probe under-trains backward and join cards; the next
  kill test should stop on a probe that covers every card kind a condition trains on (see report §7).
- Correction: the 2026-11-27 entry said backward cards add "18% to B0"; they add 22% of B0 (18% of B1).

## 2026-12-03 — Kill test v2 overnight (all card kinds trained) and follow-up evaluation

- Queue `bash scripts/overnight.sh 07:15 09:00`, 02:26–07:08. All 8 training runs fit (estimates were too
  pessimistic: 7–62 min per run, 4.3 h of training in total), then 8 evaluations of v2 and 8 re-evaluations of v1
  (filter plans, dev traces, error model v2), report, paper and LaTeX. Per-job times: `docs/experiment_timings.md`.
- Every run stopped on the all-kinds 95% target (F 2 epochs; F+B 6; F+J 9/7; F+J_oracle 8/9). No plateau stops,
  no cap.
- Results (report §"Follow-up after review", numbers from macros): F+B gold plan intersect/shared rise to about
  half of questions (v1 about 12–17%); F+B still above the best join result overall; join cards win on the
  compositions they cover. Filter plans add little now. H2 and H3 counter-criteria met (H2 confounded by epochs).
- Checks before believing it: training stopped for the stated reason (train_log); no gold/filter set-question
  call hit the 512-token limit (truncations are runaway direct-reasoner outputs and a few correct oracle chain
  answers); A-phrasing p_i ≈ 100% is the training-card probe, so expected.
- Error model v2 under-predicts F+B shared badly. Diagnosis from dev traces: per-name recall ≈ exact-set rate in
  every (relation, bin) cell, so list errors are all-or-nothing and the independence product collapses. A
  post-hoc exact-rate variant matches the observed value (table `diag_shared`; decision 22).
- Review's mentor oddity: only v1 F+J seed 1; gone in v2. New one: "What is the alma mater of X?" fails for
  studied_at in long-trained runs (answers a person); the other studied_at phrasing is ~100% (`diag_templates`).
- F+J_oracle shared (gold plan) differs strongly between seeds; not explained yet.

## 2026-12-04 — v3 first night (budget multiplier, equal-epoch control, counting view)

- Setup before any run: hypotheses H5–H10 frozen at b9689cc; v3 code 57f2b59 (snapshot used by the queue).
- Queue `bash scripts/overnight_v3.sh 09:10`, 02:21–08:54, then analyze-cost, report, paper, latex (auto commit
  2b82ef3). Ran: A1a/b (F, 6 epochs, s0/s1), A2–A7 (m = 2 and 4: F+J_oracle, F+J, F+B+J, s0), B3a/b (kill test v2
  F and F+B seed 2), C1a–d (smoke m = 1 F/F+B/F+J, m = 2 F+J). Skipped by deadline: A8 (m = 8, est. 100+ min each),
  B3c/d, B4a–f. Failed: C1e/f (smoke F+J at m = 4/8: the whole join pool is only 3.3 ΔB; budget check, rc = 1).
  Training took 26–51 min per tiny run (F+B+J at m = 4 the longest). Per-job times: `docs/experiment_timings.md`.
- Checks: stop reasons as intended (`fixed_epochs` for A1, 6 epochs; all-kinds target for the rest); F+J_oracle
  at m = 2 covers 100% of test compositions, as the counting analysis predicted (1.9 ΔB needed).
- Results (report §v3, numbers from macros): H9 holds (F at 6 epochs ≥ F+B on chains). H5 holds (F+J at m ≤ 2 well
  below F+B). Trained crossover m* = 4 on tiny (set-type mean), driven by intersect; shared joins still far behind.
  H6 counter-criterion met: F+J beats F+B+J at m = 4 on intersect. H7 counting half holds (3.0 / 4.7 / 7.8).
- Suspicious-result checks: (1) F+B shared 49.5 / 59 / 97.5 over seeds → every shared test question uses the
  works_at list and the "Give every person whose employer is X" wording transfers in some seeds and not others
  (`diag_bwd_seed`). (2) F+B+J loses to F+J → post-hoc `join_split`: F+B+J answers its own covered intersect joins
  directly far worse than F+J does; even "either reasoner" stays below F+J. Not a scoring bug: covered/uncovered
  split recomputed from card files and predictions, coverage matches the build-time numbers.
- Counting view surprise: compositions per fact are flat (≈2); join tokens per composition grow (44 → 59 → 92)
  because answers are longer lists in bigger worlds. Paper §4 sentence about N² replaced (decision 24).

## 2026-12-05 — v3 second night (second and third seeds)

- Queue 22:08–07:14 (`results/logs/overnight_v3_20261204_2208.log`). 14 training runs ok: seeds 1 and 2 of F+J,
  F+B+J, F+J_oracle at m = 2, 4 (F+J_oracle m = 4 seed 2 interrupted at 07:14 when the queue process ended with
  the Claude session), third seed of kill test v2 F+J and F+J_oracle. Epochs 340–400 s after background apps were
  closed (one slow early run while GPU memory and RAM were nearly full).
- m = 8 (A8a–c) failed in seconds at card building: the whole tiny join pool is 5.2 ΔB (decision 26).
- Seed means change two readings: m\* tiny 4 → > 4 (seed 0 was F+J's best seed at m = 4), H6 failed → holds
  (tie on intersect at m = 4, hybrid far ahead on shared).
- Suspected bug checked: F+B+J m = 2 seed 1 intersect 96.0 vs 33.5 / 53.0 for the other seeds. Leakage tests pass;
  `probes.B.backward` exact-set by list length is 0.81–1.0 for that run vs 0.44–0.83 for all F+B seeds. A real
  seed effect in query-wording transfer, the largest source of spread in v3.
- Report, paper and LaTeX regenerated by hand (the script's post-queue step never ran).
- 12:35–13:16: re-ran the interrupted F+J_oracle m = 4 seed 2 (38.3 min train, 1.4 min eval; epochs 310–330 s).
  Cell now 81.0 / 75.7 (3 seeds); no hypothesis verdict changes. The v3 laptop queue is complete. Added
  `handout.md` (project briefing for new sessions).
