# Index, Don't Join: Forward and Backward Memory Cards Plus a Reasoner as a Substitute for Cross-Document Training Data

<!--
Paper skeleton (SPEC.md §8). Rules:
- Never type a number by hand. Numbers enter only through {{table:...}} / {{fig:...}} tokens, which
  `ixmem paper` replaces with files written by `ixmem report` from results/runs/*.
- Cite only keys in paper/refs.bib, as [@key].
- `ixmem paper` renders this file to paper/main.filled.md; edit this file, not the filled one.
-->

## 1. Abstract

TODO after results. One paragraph: question, setting (fictional world, matched token budget), what the
kill test showed, how well the error model predicted it, and what remains (real data).

## 2. Introduction

*Intent:* motivate the question in five steps.

- Trained memories (models that store a corpus in their weights) need training data that connects facts
  across documents, or they fail at multi-hop questions [@memo; @entigraph; @activereading].
- That cross-document ("join") data grows with pairs of facts, so it is expensive to make and to train on.
- MeMo builds it from question-derived groups of documents [@memo]. TODO: describe MeMo's grouping
  precisely after re-reading the paper (see `realdata/README.md`).
- Databases do not precompute joins: they build indexes (forward and backward) and join at query time.
- Our question: at a matched training budget, can forward + backward cards plus a reasoner that queries
  the memory replace join cards? And can a simple error model predict where it cannot?
- Three findings planned: (1) real data, question-derived vs automatic grouping (next phase);
  (2) substitution on a fictional world (this draft); (3) backward cards from real documents (next phase).

TODO: tighten once results exist.

## 3. Related work

*Intent:* four short paragraphs; cite only `refs.bib`. TODO: check each one-line characterization against
the paper before submission.

**Synthetic data for knowledge injection.** Rewriting a corpus into many synthetic training documents to
teach a model its facts: synthetic continued pretraining [@entigraph], active reading [@activereading],
graph-based synthesis [@synthesizeongraph], atomic-fact-conditioned synthesis [@afcs], and MeMo [@memo].
TODO: one sentence on how each relates to join data.

**Limits of in-weight composition and the reversal curse.** Models that know A→B often cannot answer B→A
[@reversetraining], and composing two stored facts without writing out the intermediate step is unreliable
[@twohoplatent; @grokked; @multihopexposure]. These motivate backward cards and an explicit reasoner.
TODO: verify the claims attributed to each.

**Corpus-as-model systems.** Storing a corpus in trained parameters or compact trained representations
instead of retrieving text at query time [@memo; @cartridges]; the trade-off between memorizing and
retrieving [@memorizeorretrieve]. TODO.

**Capacity.** How many facts a model of a given size can store [@capacity33] and how parameter-efficient
fine-tuning stores them [@howloraremembers]; relevant because forward + backward cards cost capacity too.
TODO.

## 4. Setting

*Intent:* define the objects precisely.

- **Facts**: (subject, relation, object) triples of a generated world.
- **Cards**: *forward* (one fact, subject → object), *backward* (one relation value → the full sorted list of
  subjects), *join* (a composition of facts: chain, intersection, shared-value). Each card is rendered from
  training templates (set A); queries and test questions use a disjoint template set (B).
- **Reasoner**: answers a question by sending single-hop queries to the memory. The oracle reasoner executes
  the gold plan; the direct reasoner asks the whole question at once.
- **Turn budget** T: the maximum number of memory calls per question.
- **Cost**: training tokens per epoch, counted with the memory's tokenizer; card counts and generator calls
  are reported alongside.

## 5. A simple error model

*Intent:* state the prediction before the results. A question with a forward and b backward memory steps is
answered correctly by the oracle reasoner with probability ≈ p_f^a · p_i^b, where p_f is single-hop forward
accuracy and p_i backward (exact-set) accuracy; we use the measured probe accuracy of each step's own relation
and, for backward steps, its list-length bin. Second prediction: p_i falls with list length, so questions
that touch popular values are harder. TODO: write the per-question product formally.

## 6. Experiments

*Intent:* everything needed to reproduce.

- **World**: generated people, cities, companies, universities, instruments and countries; Zipf value
  popularity (configs/world/tiny.yaml).
- **Conditions**: F, F+B, F+J (uniform joins), F+J_oracle (joins for exactly the test compositions; a labelled
  upper bound, not a method), matched in training tokens within ±2%.

{{table:budget}}

- **Leakage controls**: disjoint template sets; no test question text inside any card; join sampling cannot
  read the test set (enforced by an import test); dev and test share no composition.
- **Memory**: SmolLM2-135M full fine-tune, early stopping on a train-phrasing probe.
- **Reasoners**: oracle vs direct, T = 1..4.

## 7. Results

*Intent:* report what the figures show; interpretation limited to the data.

{{fig:killtest}}

{{table:killtest}}

{{fig:killtest_direct}}

{{fig:turns}}

{{fig:probe_listlen}}

{{table:probes}}

{{fig:error_model}}

{{table:error_model}}

{{table:attribution}}

{{table:summary}}

{{table:summary_direct}}

TODO: one paragraph per hypothesis in `docs/hypotheses.md` (H1–H4), stating supported / not supported
against its pre-registered criterion.

## 8. Limitations

- Fictional world: clean, template-generated facts; real text is noisier.
- Oracle reasoner: executes gold plans, so it isolates memory errors but overstates what a learned reasoner
  would achieve; the LLM reasoner is future work.
- Small models (≤ 0.5B parameters) and a small world.
- Greedy decoding with a fixed output cap: very long backward lists cannot be emitted in full (truncations are
  counted in metrics.json).
- Real data still to come.

## 9. Next steps

- Finding 1 on real data: rebuild MeMo's cross-document step on MuSiQue with question-derived vs automatic
  grouping (`realdata/README.md`).
- Finding 3: extract facts from documents and invert them into backward cards (`realdata/backward_cards.md`).
- LLM reasoner behind the same memory interface (`src/ixmem/reasoner/llm_api.py`).
