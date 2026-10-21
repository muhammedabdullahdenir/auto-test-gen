from __future__ import annotations

import subprocess
import sys

import pytest
from typer.testing import CliRunner

from atg import __version__, cli
from atg.doctor import CheckResult

runner = CliRunner()


def test_version_flag() -> None:
    result = runner.invoke(cli.app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip() == f"atg {__version__}"


def test_module_entry_point() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "atg", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    assert completed.stdout.strip() == f"atg {__version__}"


def test_no_arguments_shows_help() -> None:
    result = runner.invoke(cli.app, [])
    assert "doctor" in result.output


def test_doctor_passes_in_dev_environment() -> None:
    result = runner.invoke(cli.app, ["doctor"])
    assert result.exit_code == 0, result.output
    assert "All required checks passed." in result.output


def test_doctor_fails_when_required_check_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    broken = [CheckResult(name="python version", ok=False, required=True, detail="3.8")]
    monkeypatch.setattr(cli, "run_checks", lambda: broken)
    result = runner.invoke(cli.app, ["doctor"])
    assert result.exit_code == 1
    assert "[FAIL] python version" in result.output


def test_doctor_only_warns_for_optional_check(monkeypatch: pytest.MonkeyPatch) -> None:
    optional = [CheckResult(name="git on PATH", ok=False, required=False, detail="not found")]
    monkeypatch.setattr(cli, "run_checks", lambda: optional)
    result = runner.invoke(cli.app, ["doctor"])
    assert result.exit_code == 0
    assert "[WARN] git on PATH" in result.output
