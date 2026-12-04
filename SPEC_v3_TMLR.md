# SPEC_v3_TMLR.md — from kill test to a TMLR paper

Read `CLAUDE.md` first, then `SPEC.md` (the foundations build), then this file. This file replaces the
"next steps" of the v2 report and governs everything from here to submission. Where it conflicts with
`SPEC.md`, this file wins.

---

## 0. How to use this file (instructions for Claude Code)

1. Read Parts 1 to 3 for context. They explain why each experiment exists. Do not skip them.
2. Do Part 4 (setup) during the working session, before any long run. Commit after each step.
3. Write and commit `docs/hypotheses_v3.md` (Part 5) **before** the first v3 run. Record the commit hash in
   `docs/decisions.md`.
4. Build the queue in Part 6 and run it overnight with the existing resumable runner and
   `scripts/overnight.sh`. Work strictly in priority order. Unfinished jobs continue the next night.
5. After the queue (or each morning), do Part 7 (reporting), including the plain-language `docs/STATUS.md`
   and `docs/explainer.md`.
6. Stop there. The author will read everything before the next phase. Do not start Phase C runs, an LLM
   reasoner or new conditions without being asked.

---

## 1. The author's vision (read this as a brief, not as decoration)

- **Goal.** One tight, honest paper submitted to **TMLR in late January 2027**, posted on arXiv, with the
  code public on GitHub. Solo author. TMLR accepts papers whose claims are supported by accurate,
  convincing evidence and that some of its audience will find interesting. Novelty hype is not the bar.
  Correctness and clarity are.
- **What the paper must not be.** Not "I did this, then this, here are numbers, do what you want with
  them." Not AI-generated slop dressed as research. Every section serves one question and a small set of
  claims. Claims are cut down to what the evidence supports, never inflated.
- **What it should be.** A precise question that a real group of practitioners faces, a controlled answer,
  a law-like result where possible, honest limitations, and a reusable harness others can run.
- **Why it matters to the author.** A credible research artifact for SWE and quant internship applications
  (cutoff around July/August 2027) and a demonstration of careful, reproducible engineering. The author
  directs scope and writes the paper; AI writes code, runs experiments and checks work. The author wants
  to **understand** every result, so reports must explain, not just list.
- **Hardware.** Laptop, NVIDIA RTX 2050 (4 GB VRAM), 8 GB RAM. Overnight runs are fine; days are for
  building. No paid compute unless a run is truly impossible locally; if so, say so in `STATUS.md` and stop.

---

## 2. Where we are (context from the v1 and v2 kill tests)

Setting: a generated fictional world (persons, cities, companies, universities, instruments, countries),
facts stored in a 135M memory model (SmolLM2-135M, full fine-tune), queried by a reasoner. Three card kinds:
forward ("Rao was born in Pune"), backward ("Born in Pune: Riya, Kabir, Rao"), join (cross-document
compositions). Conditions F, F+B, F+J (uniform joins), F+J_oracle (joins for the test compositions,
labelled upper bound), budget-matched on training tokens per epoch.

Kill test v2 (every card kind trained to 95% on train phrasing; 2 seeds; oracle reasoner unless noted):

| Result | Numbers |
| --- | --- |
| F+B on set questions | intersect 48.3%, shared 54.2% |
| Best join result (F+J_oracle, direct reasoner) | intersect 38.2%, shared 45.8% |
| Realistic joins (F+J uniform, direct reasoner) | intersect 19.8%, shared 13.0% |
| Joins on compositions they cover vs. don't | 76–86% vs. 0–2% (direct reasoner) |
| Chains with reasoner | F+B chain2 95.2%, chain3 100%; joins add nothing |
| Backward lists, train phrasing / query phrasing | 95–100% / 65–79% exact-set |
| Join coverage at matched budget | oracle 51.8% of join-able test compositions; uniform 20.1% |

What we learned:
- The v1 loss was under-training. Once trained, list length stops mattering (H3 counter-criterion met).
- F+B wins because it covers every composition. Joins are more accurate per covered question but cover
  too little at a matched budget. This is the index-vs-join trade-off, measured with both sides trained.
- List errors are all-or-nothing (a wrong list misses most names), which broke the per-name error model.
- The largest remaining error is phrasing transfer: lists are recalled almost perfectly in training phrasing
  and much less in query phrasing.
- One query phrasing ("What is the alma mater of X?") gets mapped to the wrong relation after long training.
- H2 counter-criterion met but confounded: F stopped after 2 epochs, F+B after 6.
- Seed variance is large for some join cells (F+J_oracle shared, gold plan: 1.5% to 30.0%).

What the v2 result does **not** yet show: a reviewer can say "a complete index obviously beats a partial
join set at equal budget." The v3 experiments answer that by measuring **where the crossover is and how it
moves with corpus size**, which is not obvious.

---

## 3. The paper: audience, question, claims

### 3.1 Audience (in priority order)

1. **Primary: people who turn a corpus into model weights** (MeMo, Cartridges, EntiGraph-style synthetic
   continued pretraining, Synthesize-on-Graph, AFCS, Active Reading, and practitioners doing this for
   private documents). They decide, today by intuition, how much synthetic budget goes to single facts and
   how much to cross-document combinations.
2. **Secondary: people evaluating such systems.** Takeaway: cross-document synthesis guided by test
   questions inflates results (MeMo's step-5 groups are built from each question's evidence documents).
3. **Secondary: people studying how models store knowledge.** Side findings: long backward lists are
   learnable by a 135M model; list recall is all-or-nothing; a phrasing gap; relation confusion with longer
   training.

### 3.2 The question (use this wording, or tighten it; do not broaden it)

> When a reasoner queries a trained memory, how should a fixed synthetic-data budget be split between an
> **index** (forward and backward facts) and **joins** (cross-document combinations), and how does the
> best split change as the corpus grows?

### 3.3 Claims (each needs one figure and has a stated kill condition)

| ID | Claim | Main evidence | Kill condition |
| --- | --- | --- | --- |
| C1 | At small budgets, the whole budget should go to the index; joins only pay off after the index is complete, and then mostly as an addition to it | Accuracy vs. budget for F+B, F+J, F+J_oracle, F+B+J (tiny world) | F+J at ≤ 2× the index's extra cost matches F+B on set questions |
| C2 | The budget joins need to match the index grows faster than the index's own cost as the corpus grows | Crossover budget at 3 world sizes; plus the counting analysis (§6.1) | Ratio of join-to-index cost needed is flat or falls with world size |
| C3 | Most of the index's remaining error is phrasing transfer, and more backward phrasings fix much of it cheaply | F+B_rich vs. F+B probes and set accuracy, plus cost | Query-phrasing backward accuracy improves by < 10 points |
| C4 | The ordering survives real facts | 2WikiMultiHopQA with gold evidence triples (Phase C; may slip) | Ordering flips on real data |
| Ctrl | Results are not artefacts of epochs or seeds | Equal-epoch F; 3 seeds at key points | Key gaps inside seed range, or vanish with equal epochs |

---

## 4. Setup work (do during the session, before any overnight run)

Each item: implement, add or extend tests, run `uv run pytest`, commit.

1. **Budget multiplier.** Let ΔB = tokens of backward cards in the condition's world (the index's extra
   cost over F; ΔB = 45,815 on tiny). Add `join_budget_multiplier m` to experiment configs. Join tokens =
   m · ΔB (±2%). For F+B+J, join tokens = (m − 1) · ΔB on top of full backward cards, so F+B+J at m has the
   same total budget as F+J at m. Log m, tokens, cards and coverage in `budget.json` and `metrics.json`.
2. **F+B+J condition** wired into the runner (it exists in code; make sure eval, report and paper filling
   handle it).
3. **Oracle saturation.** If the test compositions need fewer tokens than m · ΔB, F+J_oracle tops up with
   uniform joins (already the rule; keep it labelled). Report the m at which oracle coverage reaches 100%.
4. **F+B_rich.** Backward cards rendered with every A template (same number of phrasings per item as
   forward cards). Its extra cost ΔB_rich is reported; compare against F+J at the same total tokens.
5. **Equal-epoch mode.** `train.fixed_epochs: N` disables early stopping. Used for the H9 control.
6. **World sizes.** Confirm `smoke`, `tiny`, `small` world configs exist with the same relation schema and
   Zipf s = 1.1. Record entity and fact counts in `stats.json`.
7. **Counting analysis (no training).** `ixmem analyze-cost`: for each world size, compute
   (a) index tokens ΔB, (b) tokens for uniform joins to cover 50%, 90% and 100% of all join-able
   compositions, (c) tokens for oracle joins to cover all test compositions. Output
   `results/cost_analysis.csv` and `cost_vs_world.png`. This is half of C2 and costs minutes.
8. **Compute-matched view.** In reports, alongside budget (tokens per epoch), show total training tokens
   (tokens per epoch × epochs). Join conditions often train for more epochs, and readers must see that.
9. **Queue dry-run.** `ixmem queue --plan configs/queue/v3.yaml --dry-run` prints jobs in order with an
   estimated duration for each (from v2 timings scaled by tokens), and the cumulative time.
10. **Smoke check.** Run every new condition once on the `smoke` world on CPU or GPU before the night.

---

## 5. Pre-registered hypotheses v3 (write to `docs/hypotheses_v3.md`, commit before any v3 run)

Do not edit `docs/hypotheses.md` (v1, frozen). Copy these, add any precise threshold you need, then freeze.

- **H5 (C1).** On tiny, intersect and shared, best reasoner per condition: F+J needs m ≥ 4 to reach F+B's
  accuracy at m = 1. *Counts against:* F+J at m ≤ 2 within 3 points of F+B.
- **H6 (C1, hybrid).** At every m ≥ 2, F+B+J ≥ F+J at the same m on intersect and shared. *Counts against:*
  F+J beats F+B+J by more than seed range at any m ≥ 2.
- **H7 (C2).** The ratio (join tokens needed to match F+B on set questions) / ΔB increases from smoke to
  tiny to small, both in the counting analysis and in trained runs where available. *Counts against:* flat
  or decreasing.
- **H8 (C3).** F+B_rich raises query-phrasing exact-set backward accuracy by ≥ 10 points over F+B and
  raises set-question accuracy. *Counts against:* < 10 points.
- **H9 (control).** With equal epochs (F trained for 6 epochs, matching F+B), |F − F+B| ≤ 5 points on chain2
  and chain3, oracle reasoner. *Counts against:* > 5 points (then backward cards help chains, which is
  reported as a finding, not hidden).
- **H10 (C4).** On 2WikiMultiHopQA gold triples, F+B ≥ F+J at matched budget on compositional and
  bridge-comparison questions. *Counts against:* F+J better by more than seed range.

---

## 6. Experiment queue (priority order; resumable; stop at the night's end time)

All runs use the v2 training rule: early stop when **every card kind** in the condition reaches 95% on the
train-phrasing probe; else 5-epoch plateau; cap 20 epochs. Lists may decode up to 512 tokens. Evaluate with
the oracle (gold plan), the filter plan and the direct reasoner, T = 4. Reuse v2 runs (m = 1, seeds 0 and 1)
instead of re-running them.

Estimates come from v2 timings on the RTX 2050 and are rough; the dry-run prints better ones.

### 6.1 Priority A — the crossover on tiny (C1), seed 0

| # | Job | Est. |
| --- | --- | --- |
| A0 | `analyze-cost` for smoke, tiny, small (no training) | minutes |
| A1 | Equal-epoch F, tiny, 6 epochs, seeds 0 and 1 (H9) | ~30 min total |
| A2 | F+J_oracle m = 2 | ~1 h |
| A3 | F+J m = 2 | ~1 h |
| A4 | F+B+J m = 2 | ~1 h |
| A5 | F+J_oracle m = 4 | ~1.5 h |
| A6 | F+J m = 4 | ~1.5 h |
| A7 | F+B+J m = 4 | ~1.5 h |
| A8 | F+J m = 8, F+J_oracle m = 8, F+B+J m = 8 | ~2.5 h each |

### 6.2 Priority B — phrasing and seeds (C3, Ctrl)

| # | Job |
| --- | --- |
| B1 | F+B_rich seeds 0, 1 |
| B2 | F+J at the same total tokens as F+B_rich, seed 0 |
| B3 | Seed 2 for F, F+B, F+J, F+J_oracle at m = 1 |
| B4 | Seed 1 for the m = 2 and m = 4 runs of Priority A |

### 6.3 Priority C — world size (C2)

| # | Job |
| --- | --- |
| C1 | smoke world: F, F+B, and F+J at m = 1, 2, 4, 8, seed 0 |
| C2 | small world: F+B and F+J_oracle at m = 1, seed 0 |
| C3 | small world: F+J at m = 2 and 4, seed 0 |

If a small-world run would take more than 4 hours (from the dry-run), skip it, log why in `STATUS.md`, and
continue. Do not buy compute.

### 6.4 Phase C — real data (build only if A–C are queued and time remains; do not run without being asked)

- Data: 2WikiMultiHopQA dev set. **First verify that it ships evidence triples.** If it does not, write
  that in `STATUS.md` and stop Phase C.
- Corpus: evidence triples from 500 dev questions plus triples from 2,000 other questions as distractors.
- Contamination check: score the untrained base model closed-book on the same questions and report it.
- Map question types to plans: compositional and inference → chain plans; comparison → compare;
  bridge-comparison → chain plus compare. 2Wiki has no intersection type; say so in the paper.
- Conditions: F, F+B, F+J (uniform over the triple graph), F+J_oracle (labelled), matched budgets.
- Note in `decisions.md`: the corpus is built from question evidence, which favours every condition
  equally but means absolute numbers are not comparable with MeMo's.

---

## 7. Reporting (each morning, and after the queue)

1. `ixmem report` and `ixmem latex`: extend the existing report with a **v3** section. Keep v1 and v2
   sections unchanged.
2. Required figures:
   - `crossover_tiny.png`: set-question accuracy vs. budget multiplier m for F+B (single point or flat
     reference line), F+J, F+J_oracle, F+B+J; best reasoner per condition; seed range where available.
   - `cost_vs_world.png`: index tokens vs. join tokens needed (counting analysis), by world size.
   - `crossover_vs_world.png`: trained crossover m by world size (where runs exist).
   - `phrasing.png`: F+B vs. F+B_rich backward probes by phrasing.
   - Keep all v2 figures.
3. `report/hypotheses.py`: apply H5 to H10 mechanically, as for H1 to H4.
4. **`docs/STATUS.md`** (for the author; plain language; one page):
   - what ran, what did not and why;
   - each claim C1 to C4: supported / not supported / not yet tested, with the one number behind it;
   - anything surprising, and anything that looks like a bug;
   - the decision the author needs to make next.
5. **`docs/explainer.md`** (for the author to learn from; no jargon without a definition): for each
   experiment, a short paragraph on why it exists, what it changes compared with the baseline, how to read
   its figure, and what each possible outcome would mean. Include one worked example per question type
   (intersect, shared, chain2), traced through the actual memory calls of a real test question from the
   run, showing where it went right or wrong.
6. `docs/lab_notebook.md`: dated entry per night.

---

## 8. Paper shape (for `paper/main.md`; update the skeleton, do not write final prose)

Working title: **Index, Don't Join: How to Spend a Synthetic-Data Budget When a Reasoner Queries a Trained
Memory.**

1. Introduction: the decision practitioners face; MeMo-style cross-document synthesis is expensive and,
   in MeMo, built from question-derived groups; the database analogy; the question (§3.2); claims C1–C4.
2. Related work: synthetic data for knowledge injection; reversal curse and limits of latent composition;
   corpus-as-model systems; capacity. Only `refs.bib` entries. Each characterisation must be checked
   against the paper by the author before submission; mark each with `TODO-verify`.
3. Setting: world, cards, conditions, budget unit, reasoners, leakage controls.
4. A counting view of cost (the analysis in §4.7), with one short proposition: an index of N facts costs
   O(N) cards and answers a k-step question in k lookups, while join coverage needs a set that grows
   roughly as N². Proof goes to the appendix. Keep it modest.
5. Results: C1 crossover; C2 world size; C3 phrasing; C4 real data if done; controls.
6. What we learned about the memory: all-or-nothing lists, phrasing gap, relation confusion.
7. Limitations: fictional world, oracle plans, small models, 2 to 3 seeds, real data limited.
8. Appendix: full tables, per-run compute, hypotheses and counter-criteria, reproduction commands.

Placeholders only (`{{fig:crossover_tiny}}` etc.). No number typed by hand. No claim beyond the evidence.

---

## 9. Rules that still apply (from CLAUDE.md, repeated because they matter most)

- Never fabricate, edit or round results by hand. Everything comes from `results/runs/*`.
- Never edit a frozen hypotheses file. Log deviations in `docs/decisions.md` with a date.
- Never tune on test. Dev for calibration and early stopping only.
- Leakage tests must pass before any run counts. Uniform join sampling must not import `questions`.
- If a result looks too good or too bad, suspect a bug first; check leakage, scoring, seeds; then report.
- Do not add citations outside `paper/refs.bib`. Do not invent papers, authors or numbers.
- Do not add conditions, models or datasets beyond this spec without the author's approval.
- Keep peak RAM under ~5 GB and peak VRAM under 4 GB; the existing OOM fallback stays on.
