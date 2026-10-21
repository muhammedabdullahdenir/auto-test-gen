"""Environment checks for ``atg doctor``.

Each check returns a :class:`CheckResult`. Required checks decide the exit code;
optional ones only print a hint, because a missing optional tool (for example
mutmut on Windows) should not block day-to-day work.
"""

from __future__ import annotations

import importlib.util
import platform
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass

MIN_PYTHON = (3, 11)


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    required: bool
    detail: str


def _module_check(module: str, *, required: bool, hint: str) -> CheckResult:
    found = importlib.util.find_spec(module) is not None
    return CheckResult(
        name=f"python package: {module}",
        ok=found,
        required=required,
        detail="installed" if found else hint,
    )


def check_python() -> CheckResult:
    version = sys.version_info
    ok = (version.major, version.minor) >= MIN_PYTHON
    wanted = ".".join(map(str, MIN_PYTHON))
    return CheckResult(
        name="python version",
        ok=ok,
        required=True,
        detail=f"{platform.python_version()} (need >= {wanted})",
    )


def check_git() -> CheckResult:
    path = shutil.which("git")
    return CheckResult(
        name="git on PATH",
        ok=path is not None,
        required=False,
        detail=path or "not found: install Git and reopen the terminal",
    )


def check_mutmut() -> CheckResult:
    if sys.platform == "win32":
        return CheckResult(
            name="python package: mutmut",
            ok=False,
            required=False,
            detail="not supported natively on Windows: run mutation tests inside WSL",
        )
    return _module_check(
        "mutmut",
        required=False,
        hint='optional: pip install -e ".[mutation]" (needed from sprint 3)',
    )


REQUIRED_PACKAGES = ("pytest", "hypothesis", "coverage", "jinja2", "typer")
DEV_PACKAGES = ("ruff", "mypy", "bandit")


def run_checks() -> list[CheckResult]:
    checks: list[Callable[[], CheckResult]] = [check_python]
    results = [check() for check in checks]
    results += [
        _module_check(name, required=True, hint='missing: pip install -e ".[dev]"')
        for name in REQUIRED_PACKAGES
    ]
    results += [
        _module_check(name, required=False, hint='missing: pip install -e ".[dev]"')
        for name in DEV_PACKAGES
    ]
    results.append(check_mutmut())
    results.append(check_git())
    return results


def all_required_ok(results: list[CheckResult]) -> bool:
    return all(result.ok for result in results if result.required)
