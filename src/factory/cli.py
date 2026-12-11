"""Command-line entry point. The `run` command arrives in later milestones."""

import typer

from factory import __version__

app = typer.Typer(help="Spec-to-PR Software Factory", no_args_is_help=True)


@app.command()
def version() -> None:
    """Print the factory version."""
    typer.echo(__version__)


@app.callback()
def main() -> None:
    """Turn a spec into a gated pull request."""
