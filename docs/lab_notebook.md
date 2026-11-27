# Lab notebook

Dated entries: what ran, what it showed, what's next. Results are quoted only from `results/runs/*`.

## 2026-11-27 — Foundations build started

- Read CLAUDE.md and SPEC.md. Hardware: NVIDIA GeForce RTX 2050 laptop GPU, 4 GB VRAM (`ixmem hw`).
- Started M0 (skeleton). Hypotheses written in `docs/hypotheses.md` before any run.

## 2026-11-27 — M0–M3 done; join coverage measured

- M0–M3 done-checks pass (`uv run pytest`: world determinism, budgets within ±2%, leakage rules 1–5,
  OracleReasoner + KBMemory = 100% on every question type for smoke and tiny).
- Tiny world budgets (seed 0, SmolLM2 tokenizer, `data/tiny/cards/.../budget_s0.json`): B0 = 211,056 tokens
  (forward), B1 = 256,871 (forward + backward). Backward cards add only 18% to B0, so the join budget at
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
