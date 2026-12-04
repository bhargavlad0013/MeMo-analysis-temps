"""`ixmem` command line. Every script in the project is a command here."""

from __future__ import annotations

from pathlib import Path

import typer

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Index, don't join: memory cards + reasoner vs join training data.",
)


@app.callback()
def _main(verbose: bool = typer.Option(True, help="INFO-level logging")) -> None:
    import logging

    logging.basicConfig(
        level=logging.INFO if verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    for noisy in ("httpx", "httpx2", "huggingface_hub", "urllib3", "filelock"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


ConfigOpt = typer.Option(..., "--config", "-c", exists=True, dir_okay=False, help="YAML config path")


@app.command()
def hw() -> None:
    """Print GPU, VRAM, CUDA, bf16 support and the recommended model config."""
    from ixmem.utils.hw import format_hw, inspect_hw

    typer.echo(format_hw(inspect_hw()))


@app.command()
def world(config: Path = ConfigOpt) -> None:
    """Generate the fictional world (entities, facts, stats) from a world config."""
    from ixmem.config import load_world_config
    from ixmem.world.generate import generate_and_write

    out = generate_and_write(load_world_config(config))
    typer.echo(f"world written to {out}")


@app.command()
def questions(config: Path = ConfigOpt) -> None:
    """Generate dev/test questions with gold plans from a world config (world must exist)."""
    from ixmem.config import load_world_config
    from ixmem.questions.generate import generate_and_write

    out = generate_and_write(load_world_config(config))
    typer.echo(f"questions written to {out}")


@app.command()
def cards(
    config: Path = ConfigOpt,
    seed: int = typer.Option(0, help="run seed (join sampling)"),
    condition: list[str] = typer.Option(None, help="conditions to build (default: all in config)"),
) -> None:
    """Build training cards and budget.json for each condition, from an experiment config."""
    from ixmem.cards.build import build_conditions
    from ixmem.config import load_exp_config

    resolved = load_exp_config(config)
    out = build_conditions(resolved, seed, condition or resolved.exp.conditions)
    typer.echo(f"cards written to {out}")


@app.command()
def train(
    config: Path = ConfigOpt,
    condition: str = typer.Option(..., help="training condition, e.g. F+B"),
    seed: int = typer.Option(0, help="run seed"),
) -> None:
    """Fine-tune the memory model on one condition's cards."""
    from ixmem.config import load_exp_config
    from ixmem.pipeline import train_run

    path = train_run(load_exp_config(config), condition, seed)
    typer.echo(f"trained: {path}")


@app.command(name="eval")
def eval_cmd(
    config: Path = ConfigOpt,
    condition: str = typer.Option(..., help="training condition, e.g. F+B"),
    seed: int = typer.Option(0, help="run seed"),
) -> None:
    """Evaluate a trained run: reasoners, probes, failure attribution, error model."""
    from ixmem.config import load_exp_config
    from ixmem.pipeline import eval_run

    path = eval_run(load_exp_config(config), condition, seed)
    typer.echo(f"metrics: {path}")


@app.command()
def run(
    config: Path = ConfigOpt,
    seed: list[int] = typer.Option(None, help="only these seeds (default: all in config); run ids unchanged"),
) -> None:
    """world -> questions -> cards -> train -> eval for every condition x seed (resumable)."""
    from ixmem.config import load_exp_config
    from ixmem.pipeline import run_experiment

    done = run_experiment(load_exp_config(config), seeds=seed or None)
    typer.echo(f"{len(done)} runs complete")


@app.command()
def report(
    runs_dir: Path = typer.Option(Path("results/runs"), help="folder of run folders"),
    out_dir: Path = typer.Option(Path("results"), help="where summary.csv and figures go"),
) -> None:
    """Aggregate run metrics into results/summary.csv and draw figures."""
    from ixmem.report.figures import make_report

    paths = make_report(runs_dir, out_dir)
    for p in paths:
        typer.echo(f"wrote {p}")


@app.command()
def paper(
    results: Path = typer.Option(Path("results"), help="results folder (summary.csv, figures/)"),
    paper_dir: Path = typer.Option(Path("paper"), help="paper folder"),
) -> None:
    """Fill paper tables and figures from results; render paper/main.filled.md."""
    from ixmem.report.paper_fill import fill_paper

    out = fill_paper(results, paper_dir)
    typer.echo(f"paper rendered to {out}")


@app.command()
def latex(
    compile_pdf: bool = typer.Option(True, "--compile/--no-compile", help="build the PDF with latexmk"),
    out_pdf: Path = typer.Option(Path("index_not_join_report.pdf"), help="copy of the PDF for easy access"),
) -> None:
    """Regenerate latex/generated/* from results (macros, tables, figures, refs) and build the PDF."""
    from ixmem.report import latex as lx

    paths = lx.write_latex_inputs(Path("results/runs"), Path("results"), Path("latex"), Path("paper"))
    typer.echo(f"{len(paths)} LaTeX inputs written")
    if compile_pdf:
        typer.echo(f"PDF: {lx.compile_pdf(Path('latex'), 'report', out_pdf)}")


@app.command(name="analyze-cost")
def analyze_cost(
    worlds: str = typer.Option(
        "smoke,tiny,small", help="comma-separated world names (configs/world/<name>.yaml)"
    ),
    model: Path = typer.Option(
        Path("configs/model/smollm_135m.yaml"), help="model config (its tokenizer is used)"
    ),
    n_sample: int = typer.Option(2000, help="compositions sampled per join kind to estimate pool tokens"),
) -> None:
    """Counting analysis, no training: index tokens vs. join tokens for coverage, per world size."""
    from ixmem.report.cost import analyze_cost as run

    for p in run(
        [f"configs/world/{w}.yaml" for w in worlds.split(",")], str(model), Path("results"), n_sample
    ):
        typer.echo(f"wrote {p}")


@app.command()
def queue(
    plan: Path = typer.Option(
        ..., "--plan", exists=True, dir_okay=False, help="queue YAML (jobs in priority order)"
    ),
    until: str = typer.Option("09:00", help="HH:MM: a job starts only if its estimate ends before this time"),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="print jobs, estimates and cumulative time; run nothing"
    ),
    reference: str = typer.Option(
        "results/runs/killtest2_*/metrics.json", help="runs used for time estimates"
    ),
) -> None:
    """Run train+eval jobs in priority order until a deadline (resumable; timings logged)."""
    from datetime import datetime, timedelta

    from ixmem import queue as q

    rows = q.plan_rows(q.load_plan(plan), q._reference(reference))
    typer.echo(q.format_plan(rows))
    if dry_run:
        return
    hh, mm = (int(x) for x in until.split(":"))
    now = datetime.now()
    deadline = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if deadline <= now:
        deadline += timedelta(days=1)
    q.run_queue(rows, deadline)
    typer.echo("QUEUE DONE")


if __name__ == "__main__":  # pragma: no cover
    app()
