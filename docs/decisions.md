# Decisions

Dated log of design choices and why. Newest at the bottom.

## 2026-11-27 — Initial decisions (from SPEC.md §2)

| Decision | Choice | Why |
| --- | --- | --- |
| Corpus | Fictional world generated from code | Every fact and every answer is known exactly; no pretraining contamination |
| Memory model | `HuggingFaceTB/SmolLM2-135M` full fine-tune (default) | Fits 4 GB VRAM with fp16, gradient checkpointing and small batches |
| Memory alternatives | `SmolLM2-360M` + LoRA; `Qwen2.5-0.5B` + LoRA (remote only); tiny GPT-2 from scratch (CPU smoke tests) | Same code, different config |
| Primary reasoner | Oracle planner: executes each question's ground-truth plan by querying the memory | Separates "memory forgot" from "reasoner asked badly"; needs no GPU |
| Secondary reasoner | LLM via API behind the same interface (stub in this build) | Added once the oracle results exist |
| Card vs query phrasing | Disjoint template sets: train templates A, query/test templates B | Tests real recall, not string matching |
| Budget unit | Training tokens per epoch, counted with the memory's tokenizer | Fair comparison between conditions; cards and generator calls also reported |
| Decoding | Greedy, batched, `max_new_tokens` 16 (single answers) or 96 (lists) | Deterministic |

## 2026-11-27 — Implementation choices made during the foundations build

These fill gaps the spec leaves open. Each is a config knob where that makes sense.

1. **Environment on the laptop.** `uv` is installed in a project-local bootstrap venv (`.tools/`), managed
   Python in `.uv/python`, Hugging Face cache in `.cache/huggingface` (all gitignored, see
   `scripts/dev_env.sh`). Torch comes from the CUDA 12.6 wheel index (`pyproject.toml`), which works on the
   RTX 2050 laptop and on Kaggle/Colab GPUs.
2. **Name length.** "2 to 3 tokens each" is applied to every entity's *full* name (persons: "First Last"),
   counted with a leading space as names appear mid-sentence. Keeps backward lists short enough to train on.
3. **Seeds.** World and questions are seeded by the world config's `seed` (questions are identical across
   conditions and run seeds, so conditions are compared on the same test set). Join sampling, data order and
   model init use the run seed. Sub-streams come from `derive_seed(seed, name...)`.
4. **Pipeline order is world → questions → cards.** The oracle join policy and coverage need the test
   compositions, so questions exist before cards. The uniform sampler still never sees them: `cards/join.py`
   does not import `questions` (tested), and compositions are enumerated from the fact table in
   `world/compose.py`, which both sides share.
5. **"shared" is a join kind.** The spec names two join kinds (chain, intersection). The kill-test figure
   includes `shared` questions ("Who else works where Rao works?"), which are a chain whose second hop is
   backward. Join cards for `shared` compositions are generated as a chain variant so that F+J_oracle can
   cover them; otherwise the F+J_oracle upper bound would be meaningless on that type. `compare` questions get
   no join cards (not one of the spec's join kinds); their coverage is reported as 0.
6. **Join cards per composition: one A template per form (2 cards), not all 8.** Measured on `tiny`, seed 0,
   before any training (`build_all` output): the join budget B1 − B0 is only ~46k tokens (backward cards are
   22% of B0, i.e. 18% of B1; corrected 2026-12-01 from "18% of B0"). Rendering each composition with all 8 A templates covers 5.4% (uniform) and 11.9% (oracle) of
   the join-able test compositions; 2 per form gives 10.1% / 22.9%; 1 per form gives 20.1% / 47.4%.
   With all 8, F+J_oracle would be a starved "upper bound" and H1 would pass for the wrong reason, so the
   default is `join_templates_per_form: 1` (template chosen per composition by a fixed hash), which gives the
   join conditions their best showing. The cost: a join item is seen in 2 phrasings per epoch versus 8 for a
   fact. `null` restores exposure parity. Even at this setting the oracle join set cannot hold every test
   composition at matched budget; this is a property of join cost, not a bug.
7. **Oracle top-up.** F+J_oracle uses exactly the test compositions of join-able types. If they need fewer
   tokens than B1, the remainder is filled with uniformly sampled compositions (labelled `oracle_topup`); if
   they need more, they are subsampled (seeded). Coverage is reported either way.
8. **Long sequences.** `seq_len` (96) is the nominal length that sets the micro-batch token cap
   (`micro_batch × seq_len`); batches are formed by length so long backward lists (which the spec says to keep
   whole) are trained in smaller micro-batches instead of being truncated. `max_seq_len` (1024) is a hard cap
   and every truncation is logged.
9. **Loss only where needed.** Logits are computed only at target positions (answer tokens for QA cards, all
   tokens for statements). Same loss, much less memory with a 49k vocabulary.
10. **Checkpoints.** The best checkpoint (by the train-phrasing probe) is saved in fp16. The final checkpoint is
    saved separately only if it differs from the best epoch; otherwise `final.json` points to the best one.
    This halves disk use on a laptop with ~20 GB free.
11. **Probe facts.** The train-phrasing early-stopping probe uses a seeded sample of facts (`probe_n_facts`)
    with template set A. The test-side probes (p_f, p_i) use template set B on a seeded sample of facts per
    relation and on every (relation, value) backward list.
12. **Error model.** Predicted accuracy is computed per question (product of the probe accuracy of each memory
    step, using the gold list length for backward steps) and then averaged per type. This is the §4.8 formula
    applied to each question's own steps.
13. **Failure attribution** adds one label, `over_budget`, for plans needing more calls than `max_turns`, so that
    labels add up to the wrong-answer count at every T. The spec's four labels are used at T = 4, where every
    plan fits.

## 2026-11-27 — Before the kill test

14. **H1's comparison reasoner.** `docs/hypotheses.md` (written before any run) compares F+B with the oracle
    reasoner against the join conditions "with their best reasoner (oracle or direct)". This is the stricter
    reading of SPEC §9 for H1: join cards exist to serve the direct reasoner, so the join conditions are
    credited with whichever reasoner does better. `killtest.png` itself follows SPEC §4.9 (oracle, T = 4);
    `killtest_direct.png` shows the direct reasoner.
15. **Kill test run seed by seed.** Measured cost is ~18–25 min per run on the laptop, ~3 h for all 8. To respect
    the 2–3 h limit for unsupervised jobs, `ixmem run --seed 0` and `--seed 1` are run as separate jobs. Run ids
    do not change.
16. **Value labels on `killtest.png` bars**, so a 0% bar reads as zero rather than missing.

## 2026-12-03 — After the external review of the v1 report

17. **Kill test v2** (`configs/exp/killtest2.yaml`): early stopping on a train-phrasing probe over every card kind
    the condition trains on (forward, backward, join; each ≥ 95%), else 5-epoch plateau or 20-epoch cap; 512 new
    tokens for list answers in probes and evaluation. v1 runs are kept as they are (their run ids are unchanged:
    new train fields are left out of the config hash while at their defaults, tested).
18. **Filter plans** (`oracle_filter`) are an additional, evaluation-only reasoner. They do not replace the gold
    plan in `killtest.png` or in the hypothesis checks; H1 keeps its pre-registered definition (oracle reasoner
    for F+B). Filter results are reported beside it, with memory calls per question.
19. **Error model.** H4's pre-registered criterion (MAE ≤ 10 points over (type, condition) cells, test-side probes)
    is still what the hypothesis table checks. In addition, every run now reports (a) the v1 model's error on
    multi-step types only, and (b) error model v2, calibrated on dev traces with per-name recall for backward steps.
    These are extra reporting, not a change to H4. `docs/hypotheses.md` is not edited.
20. **Kill test v2 checks the same H1–H4 counter-criteria** on the new runs (a replication under better training),
    reported in a separate table; v1's table is unchanged.
21. **Overnight queue order** F+B, F+J_oracle, F+J, F (seed 0), then seed 1, with a training deadline so the
    evaluation and report finish by morning; skipped runs are logged in `docs/experiment_timings.md`.
22. **(2026-12-03, after kill test v2) Post-hoc diagnostics, reported as such.** Two read-only diagnostics were
    added to `ixmem report` (`report/diagnostics.py`, tables `diag_shared` and `diag_templates`):
    (a) error model v2's shared prediction next to a variant using the dev exact-set rate of the backward step,
    because v2 badly under-predicted F+B shared (per-name recall ≈ exact-set rate on dev: list errors are
    all-or-nothing, so recall^(n-1) collapses); (b) forward probe accuracy per query template, because one
    `studied_at` phrasing fails with longer training. Error model v2 itself is not changed and its reported numbers
    stand; the variant is labelled post hoc. H2's counter-criterion is met in v2 but confounded by unequal epochs
    (F stops after 2 epochs, others 6–9); the planned control is equal-epoch training of F. `docs/hypotheses.md`
    is not edited.
23. **(2026-12-04) v3 setup (SPEC_v3_TMLR.md).** Hypotheses H5–H10 frozen in `docs/hypotheses_v3.md` at commit
    b9689cc, before any v3 run. New config fields (`cards.join_budget_multiplier`, `train.fixed_epochs`) are
    hash-neutral at their defaults, so v1/v2 run ids are unchanged (tested); each multiplier gets its own card
    folder (`cards/<tokenizer>/m<m>/`). The v2 runs are the m = 1 points.
    **F+B_rich (spec §4.4, B1/B2, H8) is not built:** the spec defines it as backward cards "rendered with every
    A template (same number of phrasings per item as forward cards)", but F+B already does exactly that
    (4 statement + 4 QA A templates for both forward and backward cards, `cards/backward.py`). A rich condition
    would need new backward phrasings, i.e. a new condition beyond the spec; left to the author (STATUS.md).
    **Queue order:** strict priority, but when a job's estimate would pass the deadline it is skipped and later,
    smaller jobs may still run (they cannot delay a higher-priority job, which would not fit anyway); skipped
    jobs stay in the plan and run next night (resumable).
24. **(2026-12-04, after the first v3 night) Post-hoc diagnostics and two observations, reported as such.**
    (a) `report/join_diag.py` (table `v3/join_split`): direct-reasoner accuracy on covered vs. uncovered set
    questions, gold plan, and "either reasoner right", added because \FBJ{} lost to \FJ{} at m = 4 (H6's
    counter-criterion met). The "either" column bounds a per-question strategy choice; no such reasoner exists
    and none was added. (b) `diag_bwd_seed` (kill test v2): \FB{} per seed, shared accuracy next to the weakest
    backward query wordings, added because \FB{} shared ranged 49.5–97.5 over three seeds. Observation: all 200
    shared test questions use the `works_at` backward list (question generator), so shared is effectively a
    one-relation measurement; changing the generator would change the test set and is left to the author.
    (c) Smoke world, \FJ{} at m = 4 and m = 8 (C1e, C1f) cannot be built: the whole uniform join pool costs
    3.3 ΔB there, so the card builder's ±2% budget check fails (rc = 1, logged). Not changed: capping \FJ{} at
    the full pool would be a new rule. (d) The counting analysis shows join-able compositions grow linearly
    with facts in this generator (≈2 per fact); the rising join/index ratio comes from longer join answers.
    The paper skeleton's "N² compositions" sentence is replaced by the measured statement.
    `docs/hypotheses_v3.md` is not edited; H6 is recorded as failed.
25. **(2026-12-04 evening) Night-2 queue order.** Second seeds at m = 2, 4 first (they decide whether m\* = 4 and
    H6's failure hold), then m = 8 (F+J, F+B+J, then F+J_oracle, which already covers every test composition at
    m = 2), then the third seed of F+J/F+J_oracle at m = 1 and third seeds at m = 2, 4 as filler. Smoke F+J at
    m = 4, 8 removed from the plan (entry 24). Same conditions and configs; only order and seeds change.
26. **(2026-12-05, after the second v3 night) Three seeds reverse two single-seed readings; m = 8 impossible on
    tiny.** With seeds 0–2 at m = 2 and 4 (F+J_oracle m = 4: seeds 0–1), the pre-registered checks on seed means
    give: H6's counter-criterion **not met** (entry 24 recorded H6 as failed from seed 0 alone; that reading is
    superseded, and the earlier entry is left as written), and trained m\* on tiny **> 4** (was 4). H5 still holds.
    The tiny m = 8 jobs (A8a–c) failed at card building, like smoke m = 4/8: the full uniform join pool on tiny
    costs 5.2 ΔB, below 8 ΔB, so the ±2% budget check refuses. Not changed: a "full pool" point (m ≈ 5) would be a
    new configuration and is left to the author. The F+B+J m = 2 seed 1 outlier (intersect 96.0) was checked
    before reporting: leakage tests pass, and its query-wording backward probe is far above other runs, so it is
    reported as a seed effect. The queue process ended at 07:14 with the Claude session (B5f interrupted, partial
    run folder without metrics, ignored by the report and redone by the queue); the post-queue report step was
    run by hand. `docs/hypotheses_v3.md` is not edited.
