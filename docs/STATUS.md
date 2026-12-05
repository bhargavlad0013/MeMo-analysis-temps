# STATUS — 2026-12-05 (after the second v3 night)

Plain-language summary for the author. Numbers are copied from generated tables (`results/tables/v3/*.md`,
`results/tables/killtest2/*.md`); the report (`index_not_join_report.pdf`, section "v3") has them with context.
"m" = how many times the index's extra cost (ΔB) a condition spends on joins. Every tiny point now has
**three seeds**, except F+J_oracle at m = 4 (two). Brackets = seed range. Best reasoner per cell, %.

## What ran, what did not, and why

| ran | not run |
| --- | --- |
| F trained 6 epochs (seeds 0, 1) — the equal-epoch control | m = 8 on tiny: **impossible**, all tiny joins cost only 5.2 ΔB (cards refused, rc = 1) |
| m = 2 and m = 4: F+J, F+B+J, F+J_oracle, seeds 0, 1, 2 | F+J_oracle m = 4 seed 2: interrupted at 07:14 (the queue process ended with the Claude session); reruns with the queue |
| third seed of every kill test v2 condition (m = 1) | smoke F+J at m = 4, 8: impossible, all smoke joins cost only 3.3 ΔB |
| smoke: F, F+B, F+J at m = 1; F+J at m = 2 | F+B_rich (B1/B2): identical to F+B as specified (decision 23) |
| counting analysis on smoke, tiny, small | Phase C (real data): needs your go-ahead |

Night 2: 22:08–07:14, 14 training runs, all rc = 0 except the three m = 8 jobs. Per-job times in
`docs/experiment_timings.md`. The overnight script's report/commit step never ran (process ended); it was run by
hand on December 5 at 12:15.

## What changed since yesterday (one seed → three seeds)

- **m\* on tiny: was 4, is now > 4.** F+J at m = 4: intersect 61.0 [43.0, 72.0], shared 42.0 [23.0, 59.5]; F+B:
  46.3 [42.5, 52.5] and 69.8 [51.0, 99.0]. Mean of the two types 51.5 vs 58.1, more than 3 points short.
  Seed 0 was F+J's best seed.
- **H6: was failed, now holds.** F+B+J vs F+J at m = 2: 60.8 vs 37.3 (intersect), 71.5 vs 23.8 (shared); at
  m = 4: 62.8 vs 61.0 (a tie) and 83.7 vs 42.0. Recorded as decision 26; `docs/hypotheses_v3.md` unchanged.

## The claims, one number each

- **C1 (crossover): supported on tiny.** Uniform joins don't match the index at m = 2 or m = 4 (H5 holds). At m = 4
  they win on intersect and lose badly on shared. They can only go up to 5.2 ΔB on tiny (every join), so matching
  the index takes nearly all joins that exist. Joins on top of the index are not worse than joins alone (H6 holds).
- **C2 (corpus size): counting half supported.** Joins for 90% coverage cost 3.0 / 4.7 / 7.8 × ΔB on
  smoke / tiny / small. Trained half not decided: no world has a finite trained m\*, and smoke/tiny can't go far
  past their tested m.
- **C3 (phrasing): not tested** (no F+B_rich). But see surprise 1: phrasing transfer is the biggest source of spread.
- **C4 (real data): not started.**
- **Control (H9): holds.** F at 6 epochs: chain2 99.2, chain3 100 vs F+B 94.8 / 96.8.

## Surprises and possible bugs (checked)

1. **F+B+J at m = 2, seed 1: intersect 96.0** (seeds 0, 2: 33.5, about 53). Checked: leakage tests pass; this run's
   backward probe in the *query* wordings is near-perfect for every list length (81–100% exact), while other runs
   sit around 45–80%. The probe uses no test questions. So it is a real seed effect: whether backward lists
   transfer to unseen wordings varies by run, and it decides the index's accuracy more than the condition does.
2. **F+B shared swings 51.0–99.0 over three seeds** (same cause, one wording of `works_at`; all 200 shared test
   questions go through that list).
3. **Perfect coverage isn't enough.** F+J_oracle covers every test composition at m = 2 but scores 57.0 / 57.3; at
   m = 4 (same test joins plus more uniform ones) 81.2 / 76.8. Why the extra joins help is not examined.
4. **F+B+J answers its own joins worse than F+J** (covered intersect, direct: 64.0 vs 76.2 at m = 4). Smaller gap than
   seed 0 alone suggested (34.5 vs 90.3).
5. **Join cost grows through answer length, not combinations** (unchanged from yesterday).

## Decisions needed from you

1. **Bracket m\* on tiny:** add one point at the full join pool (m ≈ 5, "F+J = every join"); it's a new
   configuration, so your call. Without it, tiny's m\* stays "> 4".
2. **Finish the queue:** only F+J_oracle m = 4 seed 2 is left (~40 min). Run `bash scripts/overnight_v3.sh HH:MM`
   any time; it skips everything done. m = 8 jobs will fail again in seconds (harmless) unless removed from
   `configs/queue/v3.yaml` (default if you say nothing: I remove them).
3. **More seeds (5) on the index side** — the spread there is larger than the effects.
4. **Shared questions:** keep the generator (all on `works_at`), or spread shared questions over relations (new
   test set, so a new experiment).
5. **C3:** write new backward training wordings for an F+B_rich condition, or drop C3. Surprise 1 makes C3 more
   interesting than before.
6. **Trained C2 on the small world:** about 5× the tiny cost per run, so Kaggle/Colab via `notebooks/remote_run.ipynb`.
7. **Phase C (real data) / an LLM reasoner / a reasoner that chooses per question:** none started; each needs your
   go-ahead.
