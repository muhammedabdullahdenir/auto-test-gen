"""Command-line interface for atg.

Sprint 1 ships ``atg --version`` and ``atg doctor``. The ``run`` command that
drives the full pipeline is added in sprint 2, once the analyzer and generators
exist, so the CLI never advertises a command that does nothing.
"""

from __future__ import annotations

from typing import Annotated

import typer

from atg import __version__
from atg.doctor import all_required_ok, run_checks

app = typer.Typer(
    name="atg",
    help="Automated test case generation for Python functions.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"atg {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ] = False,
) -> None:
    """Automated test case generation for Python functions."""


@app.command()
def doctor() -> None:
    """Check that the Python environment has everything the project needs."""
    results = run_checks()
    for result in results:
        if result.ok:
            mark = "OK  "
        elif result.required:
            mark = "FAIL"
        else:
            mark = "WARN"
        typer.echo(f"[{mark}] {result.name}: {result.detail}")

    if all_required_ok(results):
        typer.echo("\nAll required checks passed.")
        return
    typer.echo("\nSome required checks failed. Fix the FAIL lines above.", err=True)
    raise typer.Exit(code=1)
