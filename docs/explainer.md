# Explainer: what each experiment is for and how to read it

Written for the author, to understand every result. Plain language; every term is defined the first time.
Numbers for results live in the report (`index_not_join_report.pdf`), never here; the traces below are copied
from real run files and say which file.

## Words used everywhere

- **World**: a generated fictional database of people, cities, companies, universities, instruments and
  countries, with facts like "Rao works at Staik". Sizes: `smoke` (30 people), `tiny` (300), `small` (1,500).
- **Memory**: a small language model (SmolLM2-135M) fine-tuned on text cards so it can answer one-step questions
  about the world from its weights.
- **Card**: one training text. Three kinds:
  - *forward*: one fact, asked from the subject ("Name the company that Rao works at." → "Staik");
  - *backward*: one value with **all** its subjects ("Who are all the people on the staff of Staik?" → a list);
  - *join*: a precomputed answer to a multi-step question ("Which people share an employer with Rao?" → a list).
- **Index** = forward + backward cards. The name comes from databases, which keep an index in both directions and
  combine lookups at query time instead of storing every combination.
- **Join** cards are the database's "materialised" combinations: every combination you want answered has to be
  written out and trained on.
- **Conditions** (what the memory is trained on): `F` forward only; `F+B` the index; `F+J` forward + joins chosen
  uniformly at random; `F+J_oracle` forward + joins for exactly the test questions' combinations (an unrealistic
  upper bound, labelled as such); `F+B+J` the index plus joins on top.
- **Budget**: training tokens per epoch. Conditions are compared at matched budgets. **ΔB** is what the backward
  cards cost, i.e. the price of completing the index. **m** (budget multiplier) says how many ΔB worth of joins a
  condition gets: `F+J` at m = 2 spends twice what the index costs on joins.
- **Reasoner**: the component that answers a test question by asking the memory. The *gold plan* (oracle) reasoner
  knows the right sequence of lookups; the *filter plan* fetches one list and checks each name with forward
  lookups; the *direct* reasoner asks the memory the whole question in one go (the only way joins can be used).
- **Training vs. query phrasing**: cards use template set A; test questions and probes use a disjoint set B, so the
  memory must transfer to new wordings. A **probe** asks the memory single facts or single lists to measure what
  it knows, separate from multi-step questions.
- **Exact-set**: a list answer counts only if it has exactly the right names, no more and no fewer.

## Question types (what is being asked)

- `chain2` / `chain3`: follow 2 or 3 forward links ("the founding year of the company Rao works at").
- `intersect`: people with two properties at once ("works at Staik **and** plays the Deirn"): two backward lists,
  then their overlap.
- `shared`: people who share a value with someone ("who else works where Rao works?"): one forward lookup, one
  backward list, minus Rao.

## Worked examples (kill test v2, F+B, seed 0, gold plan)

From `results/runs/killtest2_F+B_smollm135m_s0_b3041e53/predictions.jsonl`.

**chain2, right.** "Name the year when the company that employs Bath Yaend was created."
1. memory call: "Name the company that Bath Yaend works at." → *Staik*
2. memory call: "Name the year when Staik was created." → *1869* = gold. Two forward lookups, both right.

**chain2, wrong.** "Name the university where the one who served as mentor to Rand Shai studied." Gold: Dulchus.
1. "Which person acted as the mentor of Rand Shai?" → *Goul Thou* (right)
2. "What is the alma mater of Goul Thou?" → *Cho Kand*, which is a **person**, not a university.
   The second lookup uses the query wording "alma mater" that the model maps to the wrong relation (see the
   phrasing table in the report): the knowledge is there under other wordings, the wording is the problem.

**intersect, right.** "Find each person who is on the staff of Jemrathnam and at the same time performs on the
Deirn." Gold: Gro Ro, Ma Kis.
1. "Who are all the people on the staff of Jemrathnam?" → *Gro Ro, Ma Kis* (complete list)
2. "Who are all the musicians that perform on the Deirn?" → 18 names, including both
3. overlap (done by the reasoner, not the memory) → *Gro Ro, Ma Kis*. Right.

**intersect, wrong.** "Give every person who is on the staff of Vro as well as performs on the Sixgrys."
Gold: Dou Veir, Main Kou.
1. "Give every person whose employer is Vro." → *Fonwai, Krem, Mizo*: these are companies, not people.
2. "Give every person whose instrument is the Sixgrys." → *Geith, Juplel, Trairn, Zouth Kos*: three instruments and one (wrong) person.
3. overlap → empty. Wrong. The model was asked with the query wording "Give every person whose … is …"; for
   `works_at` this wording is recalled exactly only about a quarter of the time, while "Who are all the people on
   the staff of X?" is recalled almost always (report table "Backward probe per query phrasing").

**shared, right.** "Which other people share an employer with Dun Li?" Gold: Kri Peix.
1. "At which company is Dun Li employed?" → *Qaex*
2. "Who are all the people on the staff of Qaex?" → *Dun Li, Kri Peix*
3. minus Dun Li → *Kri Peix*. Right.

**shared, wrong.** "Which other people share an employer with Yi Pa?" Gold: Dai Troun, Gor Qik, Myth Mogom,
Yourn Thom.
1. "Name the company that Yi Pa works at." → *Feim*
2. "Give every person whose employer is Feim." → *Staik* (a company). Same failing wording as above. Wrong.

What the examples teach: when the memory fails on a list, it rarely misses one name. It answers a different kind
of thing (a company instead of people), so the whole list is wrong. This is why list errors are "all-or-nothing"
and why the per-name error model failed (report, kill test v2 finding 5).

## The experiments

### Counting analysis (`ixmem analyze-cost`, no training)
- **Why.** The kill test showed that the index wins at a matched budget. A sceptic says that is obvious: the
  index covers everything and a small join set does not. The counting analysis puts a number on "how much join
  budget would cover everything", per world size, without any training.
- **What it computes.** Tokens of the backward cards (ΔB), and the tokens joins need to cover 50%, 90% and 100% of
  all possible combinations, plus the tokens for exactly the test combinations. All join costs are divided by ΔB,
  which gives the m they would need.
- **How to read `cost_vs_world.png`.** Left: absolute tokens against world size (log-log). Right: join cost in
  units of the index. If the right-hand curves rise with world size, joins get relatively more expensive as the
  corpus grows.
- **Outcomes.** Rising ratio → supports C2 (joins scale worse than the index). Flat or falling → C2 is dead (H7).
  It is a property of the data, not of the model, so it is the cheapest half of C2.

### The crossover on tiny (F+J, F+J_oracle, F+B+J at m = 1, 2, 4, 8)
- **Why.** To find out how many times the index's price joins must cost before they match it. That number, and
  how it moves with corpus size, is not obvious, and it is what a practitioner deciding a budget needs.
- **What changes vs. the kill test.** Only the join budget: m · ΔB instead of ΔB. Same world, model, training rule.
  `F+B+J` keeps the full index and spends the extra (m − 1) · ΔB on joins.
- **How to read `crossover_tiny.png`.** x: m (log scale), y: accuracy on intersect (left) and shared (right),
  best reasoner per point. The blue band is the index at m = 1. Where a join curve enters the band, joins have
  caught up, at m times the price. Error bars show the spread between seeds.
- **Outcomes.**
  - F+J reaches the band only at m ≥ 4 → C1 holds: at small budgets, spend on the index (H5 holds).
  - F+J reaches it at m ≤ 2 → joins are a reasonable alternative even at small budgets; C1 weakens (H5 fails).
  - F+B+J above F+J at every m → once you have extra budget, add joins on top of the index rather than instead
    of it (H6 holds). The reverse would mean the index's tokens are better spent on joins.
  - F+J_oracle saturates early (at m ≈ 2 on tiny it can cover every test combination): above that, its extra
    budget is filled with random joins, so it shows the best a perfectly targeted join set can do.
- **What we saw (Dec 4, one seed above m = 1).** F+J catches up at m = 4, mostly through intersect; F+B+J did
  *not* beat F+J (H6 failed). The table "join_split" explains it: in the hybrid memory the trained joins are
  answered much worse when asked directly than in F+J, and the gold plan only uses the index. Read the
  "either" column as "the best a reasoner that picks the right strategy per question could do".
- **What we saw with three seeds (Dec 5), which replaces the above.** Seed 0 happened to be F+J's best seed. With
  three seeds F+J at m = 4 wins on intersect but stays far behind on shared, so it does not catch up on the mean
  (m\* > 4). F+B+J is not beaten by F+J (H6 holds; a tie on intersect at m = 4). m = 8 could not be run: on tiny,
  every possible join together costs only about 5 ΔB, so there aren't enough joins to spend 8 ΔB on. This is a
  lesson about seeds as much as about joins: one run per point gave two wrong conclusions.

### Equal-epoch control (F trained 6 epochs)
- **Why.** In kill test v2, F stopped after 2 epochs (its only card kind was learned) while F+B trained 6, and F
  did worse on chain questions. That could mean backward cards help chains, or just that F trained less.
- **What changes.** F trains exactly 6 epochs, no early stopping, last epoch kept.
- **How to read it.** Compare F (6 epochs) with F+B on chain2/chain3 in the report's control subsection.
- **Outcomes.** Gap closes to ≤ 5 points → the v2 gap was an epoch artefact; chains don't need backward cards
  (H9 holds). Gap stays → backward cards help chains, which would be reported as a finding.

### Phrasing (template tables, `phrasing.png`)
- **Why.** The largest remaining error of the index is answering in a wording it was not trained on.
- **How to read it.** `phrasing.png`: exact-set recall of backward lists by list length, training wording (solid)
  vs. query wording (dashed). The per-template tables show which query wordings fail and whether the wrong answers
  are the wrong *type* of entity (a strong sign of relation confusion rather than forgetting).
- **What we see so far.** The gap is concentrated in two backward wordings (one for `works_at`, one for `born_in`)
  and one forward wording (`alma mater`), not spread over all wordings.
- **What F+B_rich was meant to test, and why it isn't built.** The spec's F+B_rich renders backward cards with every
  training template, but F+B already does. Testing C3 properly needs *new* backward training wordings; that is the
  author's decision (STATUS.md).

### World size (smoke, tiny, small)
- **Why.** C2 says the crossover moves with corpus size. Two ingredients: the counting analysis (any size, no
  training) and trained crossovers on more than one world.
- **How to read `crossover_vs_world.png`.** x: facts in the world; dashed grey: the counting prediction (m for 90%
  coverage); dots: trained m\* (the smallest m at which F+J comes within 3 points of F+B); hollow triangles: not
  reached at the largest m tried, so m\* is above that.
- **Outcomes.** Trained m\* rising with size, in line with the counting curve → C2 supported. Flat → C2 dead.

### Seeds
- Each training run has randomness (initial data order, join sampling). A second and third seed show whether a gap
  between conditions is bigger than the run-to-run spread. A gap inside the seed range is not a result.
- Example of why this matters: F+B's shared accuracy differs by almost 50 points between seeds, because every
  shared question goes through one list (`works_at`) and whether one query wording of that list transfers is
  decided by the seed (report table "F+B per seed").
