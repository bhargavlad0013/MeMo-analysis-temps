# Index, Don't Join: How to Spend a Synthetic-Data Budget When a Reasoner Queries a Trained Memory

<!--
Paper skeleton (SPEC_v3_TMLR.md §8). The author writes the final prose. Rules:
- Never type a number by hand. Numbers enter only through {{table:...}} / {{fig:...}} tokens, which
  `ixmem paper` replaces with files written by `ixmem report` / `ixmem analyze-cost` from results/.
  A token "fig:v3/name" (in double braces) takes results/figures/v3/name.png; plain names are the v1 kill test.
- Cite only keys in paper/refs.bib, as [@key]. Every characterisation of a cited paper is marked
  TODO-verify until the author has checked it against the paper.
- No claim beyond the evidence. Claims C1-C4 and their kill conditions are fixed in SPEC_v3_TMLR.md §3.3 and
  pre-registered in docs/hypotheses_v3.md (H5-H10).
-->

## Abstract

TODO (author, after results). One paragraph: the decision practitioners face, the controlled setting, the
crossover result and how it moves with corpus size, what the memory taught us, limits.

## 1. Introduction

*Intent:* one question, a small set of claims.

- Systems that turn a corpus into model weights (synthetic continued pretraining, corpus-as-model systems)
  spend a synthetic-data budget on single facts and on cross-document combinations [@memo; @entigraph;
  @activereading; @synthesizeongraph; @afcs; @cartridges]. TODO-verify each characterisation.
- Cross-document ("join") data grows with combinations of facts; MeMo builds it from each question's evidence
  documents [@memo]. TODO-verify the grouping details against the paper (see `realdata/README.md`).
- Databases do not materialise joins: they keep forward and backward indexes and join at query time.
- **Question.** When a reasoner queries a trained memory, how should a fixed synthetic-data budget be split
  between an index (forward and backward facts) and joins (cross-document combinations), and how does the
  best split change as the corpus grows?
- **Claims.** C1 crossover (index first, joins on top); C2 the join budget needed grows faster than the index
  with corpus size; C3 most remaining index error is phrasing transfer; C4 the ordering survives real facts.
  Each claim: one figure, one stated kill condition.

## 2. Related work

*Intent:* four short paragraphs; cite only `refs.bib`.

**Synthetic data for knowledge injection.** Rewriting a corpus into many synthetic training documents to
teach a model its facts: synthetic continued pretraining [@entigraph], active reading [@activereading],
graph-based synthesis [@synthesizeongraph], atomic-fact-conditioned synthesis [@afcs], and MeMo [@memo].
TODO-verify each; one sentence on how each spends budget on combinations.

**Limits of in-weight composition and the reversal curse.** Models that know A→B often cannot answer B→A
[@reversetraining], and composing two stored facts without writing out the intermediate step is unreliable
[@twohoplatent; @grokked; @multihopexposure]. These motivate backward cards and an explicit reasoner.
TODO-verify the claims attributed to each.

**Corpus-as-model systems.** Storing a corpus in trained parameters or compact trained representations
instead of retrieving text at query time [@memo; @cartridges]; the trade-off between memorising and
retrieving [@memorizeorretrieve]. TODO-verify.

**Capacity.** How many facts a model of a given size can store [@capacity33] and how parameter-efficient
fine-tuning stores them [@howloraremembers]; relevant because the index costs capacity too. TODO-verify.

## 3. Setting

- Generated fictional world (three sizes); facts, relations, Zipf-distributed popularity.
- Cards: forward, backward (index), join; training templates (set A) disjoint from query templates (set B).
- Conditions F, F+B, F+J (uniform), F+J_oracle (labelled upper bound), F+B+J (hybrid).
- Budget unit: training tokens per epoch; ΔB = cost of the backward cards; join budget = m · ΔB.
- Reasoners: gold plan, filter plan, direct. Training rule: every card kind to 95% on training phrasing.
- Leakage controls (question phrasings and compositions never in training cards; tested).

{{table:budget}}

## 4. A counting view of cost

*Intent:* one modest proposition. An index of N facts costs O(N) tokens (each fact appears once in a forward and
once in a backward card) and answers a k-step question with k lookups. A join answer repeats a whole backward list
for every composition that uses it, so join tokens grow with the sum over values of (subjects per value)², which
grows faster than N when popularity is skewed. In our generator the *number* of compositions grows only linearly
with N; the growth is in answer length (measured below; decisions.md entry 24). TODO (author): state and prove the
proposition in this form, not as "N² pairs". The measured costs:

{{table:v3/cost_analysis}}

{{fig:v3/cost_vs_world}}

## 5. Results

### 5.1 C1: the crossover (tiny world)

{{fig:v3/crossover_tiny}}

{{table:v3/crossover_tiny}}

Direct vs. gold-plan answers per condition, covered vs. uncovered compositions (post hoc). Uniform joins run out at
the full join pool (cost table, m for 100% coverage), so m = 8 does not exist on tiny:

{{table:v3/join_split}}

### 5.2 C2: corpus size

{{fig:v3/crossover_vs_world}}

### 5.3 C3: phrasing

{{fig:v3/phrasing}}

{{table:killtest2/diag_templates_bwd}}

{{table:killtest2/diag_bwd_seed}}

### 5.4 C4: real facts

Phase C (2WikiMultiHopQA gold evidence triples). Not run yet.

### 5.5 Controls

Equal epochs (H9) and seeds; pre-registered checks:

{{table:v3/hypotheses_v3}}

## 6. What we learned about the memory

- Long backward lists are learnable by a 135M model once trained to convergence ({{table:killtest2/probes_A}}).
- Whether backward lists transfer to unseen query wordings varies strongly by seed; it decides the index's
  accuracy more than the condition does (v3 crossover seed ranges).
- List errors are all-or-nothing ({{table:killtest2/diag_shared}}).
- The phrasing gap is concentrated in a few query wordings, which the model maps to the wrong relation
  ({{table:killtest2/diag_templates}}).

## 7. Limitations

Fictional world; oracle (gold) plans; one small model; three seeds per point (seed spread on the index side is large); real data
limited (Phase C). All shared test questions use one relation (`works_at`). No reasoner combines joins with index
lookups in one answer.

## Appendix

- Full tables per experiment ({{table:killtest2/summary}}, {{table:killtest2/filter}}).
- Per-run compute ({{table:killtest2/timings}}).
- Hypotheses and counter-criteria (docs/hypotheses.md, docs/hypotheses_v3.md).
- Reproduction commands (README.md).
- v1 kill test, for the record: {{table:killtest}} {{fig:killtest}}
