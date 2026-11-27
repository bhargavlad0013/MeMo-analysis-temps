# Hypotheses

Written 2026-11-27, before any experimental run. **Frozen after M6.** Do not edit after a run that tests a
hypothesis; add a dated note to `docs/decisions.md` instead.

All comparisons are on the fictional `tiny` world, `test` split, with the memory model of
`configs/exp/killtest.yaml`, at matched training-token budget (±2%), averaged over seeds.
"Oracle reasoner" = `OracleReasoner` executing gold plans; "T" = max memory calls per question.

## H1 — Substitution on set questions

On `intersect` and `shared` questions, **F+B with the oracle reasoner (T = 4) reaches at least 80% of
F+J_oracle accuracy** (F+J_oracle evaluated with its best reasoner, oracle or direct) at matched budget,
**and beats F+J (uniform)** (again with F+J's best reasoner).

*Counts against H1:* for either type, F+B/oracle accuracy < 0.8 × F+J_oracle accuracy, or F+B/oracle accuracy
≤ F+J (uniform) accuracy, with the gap larger than the seed spread (min–max over seeds).

## H2 — Chains do not need joins when a reasoner is present

On `chain2` and `chain3` questions with the oracle reasoner, **F and F+B are close** (absolute difference
≤ 5 points). **Joins help only the DirectReasoner**: F+J or F+J_oracle improves `DirectReasoner` accuracy on chain
questions over F, but does not improve oracle-reasoner accuracy over F+B by more than 5 points.

*Counts against H2:* |F − F+B| > 5 points on chain questions with the oracle reasoner; or joins improve oracle-
reasoner chain accuracy over F+B by more than 5 points; or joins give no DirectReasoner gain over F on chains.

## H3 — Long backward lists are harder

**Backward probe accuracy (p_i, exact-set match, template set B) falls with list length**: across the bins
1, 2–3, 4–7, 8–15, 16+, accuracy is non-increasing up to seed noise, and the 16+ bin is lower than the 1 bin.

*Counts against H3:* p_i in the longest populated bin is ≥ p_i in the shortest bin, or there is no downward
trend (Spearman correlation between bin index and p_i ≥ 0) for F+B.

## H4 — A simple error model predicts oracle accuracy

For every question type and condition in the kill test, **predicted oracle accuracy (product of per-step probe
accuracies, `eval/error_model.py`) is within 10 points of observed oracle accuracy at T = 4.**

*Counts against H4:* mean absolute error over (type, condition) cells > 10 points, or any type whose error exceeds
10 points in every condition.

## Notes on measurement

- Decoding is greedy with `max_new_tokens` = 96 for list answers (SPEC §2). Lists longer than roughly 25 names
  cannot fit in 96 tokens, so the 16+ list-length bin is partly limited by the decoding cap, not only by
  memory. Truncated generations are counted in `metrics.json` so this confound stays visible. (Recorded here
  before any run, so it is not a post-hoc excuse.)
