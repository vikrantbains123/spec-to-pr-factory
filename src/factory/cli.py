"""Command-line entry point."""

import uuid
from pathlib import Path
from typing import Annotated

import typer

from factory import __version__
from factory.agents.planner import Planner, plan_to_markdown
from factory.config import AgentSettings
from factory.cost.ledger import RunLedger
from factory.cost.report import markdown_report
from factory.llm.client import LLMClient
from factory.spec.parser import SpecParseError, parse_spec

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
    try:
        parsed = parse_spec(spec.read_text(encoding="utf-8"), spec_id=spec.stem)
    except SpecParseError as e:
        typer.echo(f"Invalid spec: {e}", err=True)
        raise typer.Exit(code=2) from e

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
