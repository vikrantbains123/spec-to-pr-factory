"""Command-line entry point."""

import uuid
from pathlib import Path
from typing import Annotated

import typer

from factory import __version__
from factory.agents.coder import Coder
from factory.agents.planner import Planner, plan_to_markdown
from factory.config import AgentSettings
from factory.cost.ledger import RunLedger
from factory.cost.report import markdown_report
from factory.llm.client import LLMClient
from factory.pipeline.orchestrator import DEFAULT_REPAIR_ROUNDS, Orchestrator
from factory.spec.models import Spec
from factory.spec.parser import SpecParseError, parse_spec
from factory.tools.registry import ToolRegistry
from factory.tools.sandbox import Sandbox

app = typer.Typer(help="Spec-to-PR Software Factory", no_args_is_help=True)


@app.callback()
def main() -> None:
    """Turn a spec into a gated pull request."""


@app.command()
def version() -> None:
    """Print the factory version."""
    typer.echo(__version__)


@app.command()
def ping(
    prompt: str = typer.Option("Say hello to the Spec-to-PR factory in one sentence."),
    max_cost_usd: float = typer.Option(0.05, help="Stop if the run would cost more than this."),
) -> None:
    """Make one real Claude API call and print the reply and what it cost."""
    ledger = RunLedger(run_id=f"ping-{uuid.uuid4().hex[:8]}", max_cost_usd=max_cost_usd)
    client = LLMClient.from_env(ledger)
    response = client.complete(
        agent="ping",
        settings=AgentSettings(max_tokens=1_024, effort="low"),
        system="You are a concise assistant.",
        messages=[{"role": "user", "content": prompt}],
    )
    reply = "".join(b.text for b in response.content if b.type == "text")
    typer.echo(reply)
    typer.echo("")
    typer.echo(markdown_report(ledger))


@app.command()
def plan(
    spec: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="Spec Markdown file.")],
    max_cost_usd: Annotated[
        float, typer.Option(help="Stop if the run would cost more than this.")
    ] = 0.50,
) -> None:
    """Turn a spec into an implementation plan and print it with its cost."""
    parsed = _load_spec(spec)
    ledger = RunLedger(run_id=f"plan-{uuid.uuid4().hex[:8]}", max_cost_usd=max_cost_usd)
    result = Planner(LLMClient.from_env(ledger)).plan(parsed)

    typer.echo(plan_to_markdown(result))
    missing = result.unplanned_criteria(parsed)
    if missing:
        typer.echo("\nWarning: acceptance criteria not covered by any task:", err=True)
        for c in missing:
            typer.echo(f"- {c}", err=True)
    typer.echo("")
    typer.echo(markdown_report(ledger))


@app.command()
def code(
    spec: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="Spec Markdown file.")],
    repo_root: Annotated[Path, typer.Option(file_okay=False, help="Repository root.")] = Path("."),
    max_cost_usd: Annotated[
        float, typer.Option(help="Stop if the run would cost more than this.")
    ] = 2.00,
) -> None:
    """Plan a spec, then let the Coder agent implement it inside target/."""
    parsed = _load_spec(spec)
    ledger = RunLedger(run_id=f"code-{uuid.uuid4().hex[:8]}", max_cost_usd=max_cost_usd)
    llm = LLMClient.from_env(ledger)

    the_plan = Planner(llm).plan(parsed)
    typer.echo(plan_to_markdown(the_plan))

    result = Coder(llm, ToolRegistry(Sandbox(repo_root))).implement(parsed, the_plan)
    typer.echo(f"\n### Coder finished in {result.turns} turns\n")
    typer.echo(result.final_text)
    typer.echo("\nFiles written:")
    for f in result.files_written:
        typer.echo(f"- {f}")
    typer.echo("")
    typer.echo(markdown_report(ledger))


@app.command()
def run(
    spec: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="Spec Markdown file.")],
    repo_root: Annotated[Path, typer.Option(file_okay=False, help="Repository root.")] = Path("."),
    max_cost_usd: Annotated[
        float, typer.Option(help="Stop if the run would cost more than this.")
    ] = 3.00,
    max_repair_rounds: Annotated[int, typer.Option(min=1, max=10)] = DEFAULT_REPAIR_ROUNDS,
) -> None:
    """Full pipeline: plan, write tests, write code, verify, and repair until checks pass."""
    parsed = _load_spec(spec)
    ledger = RunLedger(run_id=f"run-{uuid.uuid4().hex[:8]}", max_cost_usd=max_cost_usd)
    orchestrator = Orchestrator(
        LLMClient.from_env(ledger), repo_root, max_repair_rounds=max_repair_rounds
    )

    result = orchestrator.run(parsed)

    typer.echo(plan_to_markdown(result.plan))
    typer.echo(f"\n### Verification after {result.rounds} round(s)\n")
    typer.echo(result.verification.summary_line())
    typer.echo("\nFiles written:")
    for f in result.files_written:
        marker = " (test)" if f in result.test_files else ""
        typer.echo(f"- {f}{marker}")
    typer.echo("")
    typer.echo(markdown_report(ledger))
    if not result.passed:
        typer.echo("\nChecks still failing after the last repair round.", err=True)
        raise typer.Exit(code=1)


def _load_spec(path: Path) -> Spec:
    try:
        return parse_spec(path.read_text(encoding="utf-8"), spec_id=path.stem)
    except SpecParseError as e:
        typer.echo(f"Invalid spec: {e}", err=True)
        raise typer.Exit(code=2) from e
