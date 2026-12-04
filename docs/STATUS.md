# STATUS — 2026-12-04 morning (after the first v3 night)

Plain-language summary for the author. Numbers are copied from generated tables (`results/tables/v3/*.md`,
`results/tables/killtest2/*.md`); the report (`index_not_join_report.pdf`, section "v3") has them with context.
"m" = how many times the index's extra cost (ΔB) a condition spends on joins. Points above m = 1 have **one seed**.

## What ran, what did not, and why

| ran | not run |
| --- | --- |
| F trained 6 epochs (seeds 0, 1) — the equal-epoch control | m = 8 on tiny (≈100 min per run; did not fit before 09:10) |
| m = 2 and m = 4: F+J_oracle, F+J, F+B+J (seed 0) | second seeds at m = 2, 4; third seed of F+J, F+J_oracle |
| third seed of kill test v2 F and F+B | smoke F+J at m = 4, 8: **impossible**, all smoke joins cost only 3.3 ΔB |
| smoke: F, F+B, F+J at m = 1; F+J at m = 2 | F+B_rich (B1/B2): identical to F+B as specified (decision 23) |
| counting analysis on smoke, tiny, small | Phase C (real data): needs your go-ahead |

Night: 02:21–08:54, 14 training runs. Per-job times in `docs/experiment_timings.md`.

## The claims, one number each

- **C1 (crossover): partly supported.** F+J needs m = 4 to match F+B on set questions (mean of intersect and
  shared: 57.8 vs 58.1), so at m ≤ 2 the index wins (H5 holds). But adding joins **on top** of the index did not
  help: at m = 4, F+B+J 45.5 vs F+J 72.0 on intersect, so **H6 failed**. The "joins mostly as an addition" half of C1
  is not supported by these runs.
- **C2 (corpus size): counting half supported.** Joins for 90% coverage cost 3.0 / 4.7 / 7.8 × ΔB on
  smoke / tiny / small. Trained half not decided (smoke can't go past 3.3 ΔB; small not trained).
- **C3 (phrasing): not tested** (no F+B_rich). Diagnostics show the gap sits in a few backward wordings and
  changes with the seed.
- **C4 (real data): not started.**
- **Control (H9): holds.** F at 6 epochs: chain2 99.2, chain3 100 vs F+B 94.8 / 96.8.

## Surprises and possible bugs (checked)

1. **F+B shared swings 49.5 / 59.0 / 97.5 over three seeds.** Every one of the 200 shared test questions goes
   through the `works_at` backward list, and the wording "Give every person whose employer is X" is recalled in some
   seeds and not others (7 / 43 / 79%). Not a bug, but it makes "shared" a one-relation measurement.
2. **F+B+J answers its own joins badly.** On intersect questions whose join it was trained on, direct accuracy is
   34.5% (F+J: 90.3%). Even picking the better of the two reasoners per question gives 48.5%, below F+J's 72.0%.
   Checked: coverage recomputed from the card files matches the build-time numbers. Cause not examined.
3. **Join cost grows through answer length, not combinations.** Compositions per fact are flat (2.0 / 2.1 / 2.2);
   tokens per join answer grow (44 / 59 / 92). The paper's "N²" sentence was replaced.
4. **Smoke m = 4, 8 failed by design**, see above (decision 24).

## Decisions needed from you

1. **Tonight's queue.** Default if you say nothing: resume as planned, second seeds at m = 2, 4 first (they decide
   whether H6's failure and m* = 4 hold), then m = 8. Run `bash scripts/overnight_v3.sh 09:10` at night.
2. **Smoke F+J beyond the pool:** drop m = 4, 8 on smoke (default), or allow "F+J = all joins" capped at the pool.
3. **Shared questions:** keep the generator (all on `works_at`), or spread shared questions over relations (new
   test set, so it would start a new experiment).
4. **C3:** write new backward training wordings for an F+B_rich condition, or drop C3.
5. **Trained C2 on the small world:** about 5× the tiny cost per run, so Kaggle/Colab via `notebooks/remote_run.ipynb`.
6. **Phase C (real data) / an LLM reasoner / a reasoner that chooses per question:** none started; each needs your
   go-ahead.
