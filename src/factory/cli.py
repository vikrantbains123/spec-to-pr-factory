"""Command-line entry point."""

import uuid

import typer

from factory import __version__
from factory.config import AgentSettings
from factory.cost.ledger import RunLedger
from factory.cost.report import markdown_report
from factory.llm.client import LLMClient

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
