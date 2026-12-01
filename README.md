# index-not-join

**Index, don't join.** Can a small trained memory model that knows every fact forwards *and* backwards,
queried by a reasoner, replace expensive cross-document ("join") training data at a matched training budget?
And does a simple error model (accuracy ≈ p_f^a · p_i^b) predict where it can't?

- Plan: [SPEC.md](SPEC.md) · rules: [CLAUDE.md](CLAUDE.md)
- Hypotheses (frozen before runs): [docs/hypotheses.md](docs/hypotheses.md)
- Design decisions: [docs/decisions.md](docs/decisions.md) · what ran: [docs/lab_notebook.md](docs/lab_notebook.md)
- Paper draft (fills itself from results): [paper/main.md](paper/main.md)
- **Report (PDF):** [index_not_join_report.pdf](index_not_join_report.pdf), built from [latex/report.tex](latex/report.tex) by `uv run ixmem latex`

## Setup

```bash
uv sync                      # Python 3.11 + locked deps (torch CUDA 12.6 wheels on Linux/Windows)
uv run python scripts/check_hw.py
uv run pytest -m "not slow"  # fast tests (CPU)
uv run pytest                # + full smoke pipeline on CPU (~2 min)
```

On the dev laptop, `source scripts/dev_env.sh` first keeps uv's Python and the Hugging Face cache inside the
project folder (`.uv/`, `.cache/`, both gitignored).

## Pipeline

Every step is an `ixmem` command; all randomness flows from config seeds (same config + seed = same bytes).

```bash
uv run ixmem world     --config configs/world/tiny.yaml   # entities, facts, stats
uv run ixmem questions --config configs/world/tiny.yaml   # dev/test questions with gold plans (template set B)
uv run ixmem cards     --config configs/exp/killtest.yaml --seed 0   # F, F+B, F+J, F+B+J, F+J_oracle + budget.json
uv run ixmem train     --config configs/exp/killtest.yaml --condition F+B --seed 0
uv run ixmem eval      --config configs/exp/killtest.yaml --condition F+B --seed 0
uv run ixmem run       --config configs/exp/killtest.yaml  # all of the above, every condition x seed, resumable
uv run ixmem report    # results/summary.csv, results/figures/<exp>/*.png, results/tables/<exp>/*.md
uv run ixmem paper     # copies figures/tables into paper/, renders paper/main.filled.md
uv run ixmem latex     # regenerates latex/generated/*, builds the PDF, copies it to the project root
```

`ixmem run` skips any run whose `results/runs/<run_id>/metrics.json` exists, so it can be stopped and
restarted. `run_id = <exp>_<condition>_<model>_s<seed>_<confighash8>`.

## Experiment configs

| Config | World | Model | Conditions | Seeds | Where |
| --- | --- | --- | --- | --- | --- |
| `configs/exp/smoke.yaml` | smoke | gpt2_scratch | F, F+B, F+J | 1 | CPU, minutes |
| `configs/exp/killtest.yaml` | tiny | SmolLM2-135M | F, F+B, F+J, F+J_oracle | 2 | laptop GPU (see lab notebook for measured times) |
| `configs/exp/grid.yaml` | small | SmolLM2-360M + LoRA | all five | 3 | remote: [notebooks/remote_run.ipynb](notebooks/remote_run.ipynb) |

## Layout

```
src/ixmem/
  world/      schema, syllable names, generator, stats, compose (fact index + compositions)
  cards/      templates (A/B), forward, backward, join, render, encode, budget, build
  questions/  types, plans (typed steps + executor), generate
  memory/     model, train, infer, kb_memory (perfect memory for tests)
  reasoner/   base (interfaces), oracle, direct, llm_api (stub)
  eval/       parse, score, probes, attribution, error_model, aggregate
  report/     collect, tables, figures, paper_fill
  pipeline.py cli.py config.py
tests/        world, templates, cards, budget, leakage, plans, parse/score, runs, paper, smoke e2e
```

## Research integrity

Results come only from `results/runs/*`, written by code. Test phrasings and compositions never leak into
training cards (`tests/test_leakage.py`). The oracle join condition (`F+J_oracle`) is a labelled upper bound,
never a method. Citations come only from `paper/refs.bib`.
