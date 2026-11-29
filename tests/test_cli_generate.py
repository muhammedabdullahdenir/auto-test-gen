"""Tests for the ``atg generate`` command."""

from __future__ import annotations

import shutil
from pathlib import Path

from typer.testing import CliRunner

from atg import cli
from atg.generators import GENERATED_MARKER
from tests.conftest import BENCHMARK_DIR, SAFE_MODULES, run_pytest

runner = CliRunner()


def test_generate_on_the_whole_benchmark_writes_and_reports(tmp_path: Path) -> None:
    # Only writes files; nothing in the benchmark is executed by `atg generate`.
    out = tmp_path / "out"
    result = runner.invoke(
        cli.app, ["generate", str(BENCHMARK_DIR / "functions"), "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert "math_utils: 6 spec test(s), 3 robustness test(s)" in result.output
    assert "network: 0 spec test(s), 1 robustness test(s)" in result.output
    assert "no robustness test for find_user: no input strategy for conn: sqlite3.Connection" in (
        result.output
    )
    assert "30 spec and 18 robustness test(s) written to" in result.output
    assert "0 example(s) and 2 function(s) skipped." in result.output
    assert "Running them executes the target code" in result.output
    names = {p.name for p in out.glob("*.py")}
    assert {"conftest.py", "test_math_utils_spec.py", "test_math_utils_robustness.py"} <= names
    assert "test_users_robustness.py" not in names


def test_generated_files_run_on_safe_modules(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    for name in SAFE_MODULES:
        shutil.copy(BENCHMARK_DIR / "functions" / f"{name}.py", target)
    out = tmp_path / "out"
    result = runner.invoke(cli.app, ["generate", str(target), "--out", str(out)])
    assert result.exit_code == 0, result.output
    run = run_pytest(out)
    # 29 spec tests (no calculator) pass; robustness finds the two crashing bugs.
    assert "2 failed, 41 passed" in run.stdout, run.stdout


def test_generate_replaces_only_its_own_old_files(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "test_old_spec.py").write_text(f"{GENERATED_MARKER} spec generator.\n", encoding="utf-8")
    (out / "test_old_robustness.py").write_text(
        f"{GENERATED_MARKER} robustness.\n", encoding="utf-8"
    )
    (out / "my_notes.py").write_text("# written by a person\n", encoding="utf-8")
    result = runner.invoke(
        cli.app, ["generate", str(BENCHMARK_DIR / "functions" / "search.py"), "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert not (out / "test_old_spec.py").exists()
    assert not (out / "test_old_robustness.py").exists()
    assert (out / "my_notes.py").exists()
    assert (out / "test_search_spec.py").exists()
    assert (out / "test_search_robustness.py").exists()
    conftest = (out / "conftest.py").read_text(encoding="utf-8")
    assert conftest.startswith(GENERATED_MARKER)
    assert str((BENCHMARK_DIR / "functions").resolve()) in conftest


def test_generate_reports_skipped_examples_and_functions(tmp_path: Path) -> None:
    target = tmp_path / "m.py"
    target.write_text(
        'def f():\n    """\n    >>> f()  # doctest: +SKIP\n    1\n    """\n', encoding="utf-8"
    )
    result = runner.invoke(cli.app, ["generate", str(target), "--out", str(tmp_path / "out")])
    assert result.exit_code == 0, result.output
    assert "skipped f example 1: doctest directive +SKIP is not supported" in result.output
    assert "no robustness test for f: no parameters to vary" in result.output
    assert "0 spec and 0 robustness test(s) written" in result.output
    assert "1 example(s) and 1 function(s) skipped." in result.output
    assert "Running them" not in result.output
    assert not (tmp_path / "out" / "conftest.py").exists()


def test_generate_reports_errors(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["generate", str(tmp_path / "missing")])
    assert result.exit_code == 1
    assert "no such file or folder" in result.output
