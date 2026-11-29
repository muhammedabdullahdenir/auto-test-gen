"""Command-line interface for atg.

Commands: ``atg --version``, ``atg doctor`` (environment check), ``atg analyze``
(show what the static analyzer extracts) and ``atg generate`` (write spec and
robustness tests, without running anything). The ``run`` command that drives the full
pipeline is added once the generators and runner exist, so the CLI never
advertises a command that does nothing.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

import typer

from atg import __version__
from atg.analyzer import AnalyzerError, FunctionInfo, ModuleInfo, analyze_path
from atg.doctor import all_required_ok, run_checks
from atg.generators import GENERATED_MARKER
from atg.generators.robustness import generate_robustness_tests
from atg.generators.spec import generate_spec_tests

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


def _signature(function: FunctionInfo) -> str:
    parts: list[str] = []
    for param in function.parameters:
        prefix = {"var_positional": "*", "var_keyword": "**"}.get(param.kind, "")
        text = prefix + param.name
        if param.annotation:
            text += f": {param.annotation}"
        if param.default is not None:
            text += f" = {param.default}"
        parts.append(text)
    returns = f" -> {function.return_annotation}" if function.return_annotation else ""
    keyword = "async def" if function.is_async else "def"
    return f"{keyword} {function.name}({', '.join(parts)}){returns}"


def _module_to_json(module: ModuleInfo) -> dict[str, Any]:
    data = asdict(module)
    data["path"] = str(module.path)
    return data


@app.command()
def analyze(
    path: Annotated[Path, typer.Argument(help="A .py file or a folder of .py files.")],
    as_json: Annotated[bool, typer.Option("--json", help="Print machine-readable JSON.")] = False,
) -> None:
    """Show the functions, signatures and docstring examples found in PATH (code is not run)."""
    try:
        modules = analyze_path(path)
    except AnalyzerError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    if as_json:
        typer.echo(json.dumps([_module_to_json(m) for m in modules], indent=2))
        return

    total = 0
    for module in modules:
        typer.echo(f"{module.path} ({len(module.functions)} functions)")
        for function in module.functions:
            total += 1
            hints = "full type hints" if function.has_complete_type_hints else "missing type hints"
            docs = "docstring" if function.docstring else "no docstring"
            typer.echo(f"  {_signature(function)}")
            typer.echo(f"      {hints}, {docs}, {len(function.examples)} example(s)")
    typer.echo(f"\n{len(modules)} file(s), {total} function(s).")


def _conftest(target_dir: Path) -> str:
    return (
        f"{GENERATED_MARKER}.\n"
        "# Makes the analyzed modules importable when these tests are run.\n"
        "import sys\n\n"
        f"sys.path.insert(0, {str(target_dir.resolve())!r})\n"
    )


@app.command()
def generate(
    path: Annotated[Path, typer.Argument(help="A .py file or a folder of .py files.")],
    out: Annotated[Path, typer.Option(help="Folder for the generated test files.")] = Path(
        "out/generated"
    ),
) -> None:
    """Write spec tests (docstring examples) and robustness tests (Hypothesis) for PATH.

    The target code is analyzed, never run.
    """
    try:
        modules = analyze_path(path)
    except AnalyzerError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    out.mkdir(parents=True, exist_ok=True)
    # Remove files from a previous run, but only files this tool wrote.
    for old in out.glob("*.py"):
        if old.read_text(encoding="utf-8").startswith(GENERATED_MARKER):
            old.unlink()

    spec_total = robust_total = examples_skipped = functions_skipped = 0
    for module in modules:
        spec = generate_spec_tests(module)
        robust = generate_robustness_tests(module)
        spec_total += len(spec.tests)
        robust_total += len(robust.tests)
        examples_skipped += len(spec.skipped)
        functions_skipped += len(robust.skipped)
        for generated in (spec, robust):
            if generated.tests:
                (out / generated.filename).write_text(generated.code, encoding="utf-8")
        typer.echo(
            f"{module.module_name}: {len(spec.tests)} spec test(s), "
            f"{len(robust.tests)} robustness test(s)"
        )
        for example in spec.skipped:
            typer.echo(
                f"    skipped {example.function} example {example.example_number}: {example.reason}"
            )
        for function in robust.skipped:
            typer.echo(f"    no robustness test for {function.function}: {function.reason}")

    written = spec_total + robust_total
    if written:
        target_dir = path if path.is_dir() else path.parent
        (out / "conftest.py").write_text(_conftest(target_dir), encoding="utf-8")
    typer.echo(
        f"\n{spec_total} spec and {robust_total} robustness test(s) written to {out}; "
        f"{examples_skipped} example(s) and {functions_skipped} function(s) skipped."
    )
    if written:
        typer.echo(
            f"Running them executes the target code: pytest {out}\n"
            "Only do that for code you trust; the sandboxed runner comes with `atg run`."
        )
