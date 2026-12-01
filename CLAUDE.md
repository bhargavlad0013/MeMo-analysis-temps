# CLAUDE.md — standing rules for this repo

Project: **Index, don't join.** Can a trained memory model that knows every fact forwards and
backwards, queried by a reasoner, replace expensive cross-document ("join") training data?
Full plan: `SPEC.md`. Hypotheses: `docs/hypotheses.md`. Decisions: `docs/decisions.md`.

## Hardware reality
- Dev machine: laptop, 4 GB VRAM, 8 GB RAM. Every default config must run here.
- Never load a whole dataset into memory if it can be streamed. Never hold two models on the GPU at once.
- Check `python scripts/check_hw.py` output before choosing precision. No bf16 on older GPUs: use fp16 + GradScaler.
- No vLLM, no bitsandbytes by default (both are fragile on small or Windows machines). Plain `transformers` + `torch`.
- Bigger runs go to Kaggle or Colab via `notebooks/remote_run.ipynb`. The code must not change between laptop and remote: only the config does.

## How to work
- Build milestones in order (SPEC.md §6). Don't start a milestone until the previous one's done-check passes.
- Write tests first for anything that decides correctness: world generation, plans, scoring, leakage, budgets.
- Every script is a `typer` command under `ixmem` (e.g. `ixmem world --config configs/world/tiny.yaml`).
- All randomness flows from a single `seed` in the config. Same config + seed = byte-identical outputs.
- Small, focused commits with clear messages. One milestone can be many commits.

## Research integrity (non-negotiable)
- Never fabricate, edit or "fix up" a result by hand. Results come only from `results/runs/*`, written by code.
- Never change `docs/hypotheses.md` after a run that tests it. Add a dated note in `docs/decisions.md` instead.
- Never add a citation that is not in `paper/refs.bib`. Never invent a paper, author or number.
- If a result looks too good or too bad, first suspect a bug: check leakage, scoring and seeds, then report.
- Test-question phrasings and compositions must never leak into training cards (SPEC.md §4.6). The leakage tests must pass before any experiment counts.

## Style
- Python 3.11, `uv` for the environment, `ruff` for lint/format, `pytest` for tests, type hints on public functions.
- Configs are YAML, loaded into pydantic models. No magic constants in code.
- Data files are JSONL. One record per line, with a stable `id` field.
- Keep modules small. If a file passes ~300 lines, split it.

## Report (LaTeX)
- `latex/` holds only the LaTeX report: `report.tex` (hand-written prose), `generated/` (number macros and tables
  written by `ixmem latex` from `results/runs/*`), `figures/`, `refs.bib`. Build output goes to `latex/build/`.
- After ANY change that affects the report (new runs, decisions, text), run `uv run ixmem latex`: it regenerates
  the inputs, compiles the PDF and copies it to `index_not_join_report.pdf` in the project root. Commit both.
- Numbers in the report body come only from generated macros (`\res{FB}{intersect}{oracle}` etc.), never typed.
- `2605.15156v2.pdf` (root) is the original MeMo paper: the reference for MeMo; keep it local, do not commit it.
