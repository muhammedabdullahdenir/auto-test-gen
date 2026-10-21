from __future__ import annotations

import sys

import pytest

from atg import doctor
from atg.doctor import CheckResult


def test_python_check_passes_on_supported_version() -> None:
    assert doctor.check_python().ok


def test_python_check_fails_on_old_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor, "MIN_PYTHON", (99, 0))
    result = doctor.check_python()
    assert not result.ok
    assert result.required


def test_missing_module_is_reported() -> None:
    result = doctor._module_check("surely_not_a_real_module_xyz", required=True, hint="hint")
    assert not result.ok
    assert result.detail == "hint"


def test_mutmut_is_optional_and_explains_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    result = doctor.check_mutmut()
    assert not result.required
    assert "WSL" in result.detail


def test_all_required_ok_ignores_optional_failures() -> None:
    results = [
        CheckResult("a", ok=True, required=True, detail=""),
        CheckResult("b", ok=False, required=False, detail=""),
    ]
    assert doctor.all_required_ok(results)
    results.append(CheckResult("c", ok=False, required=True, detail=""))
    assert not doctor.all_required_ok(results)


def test_run_checks_covers_every_required_package() -> None:
    names = {result.name for result in doctor.run_checks()}
    for package in doctor.REQUIRED_PACKAGES:
        assert f"python package: {package}" in names
