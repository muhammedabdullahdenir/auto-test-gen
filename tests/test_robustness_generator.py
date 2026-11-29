"""Tests for atg.generators.robustness.

The behaviour tests run the generated Hypothesis tests in a separate process, but
only on the benchmark modules listed in SAFE_MODULES: random inputs must never
reach functions that touch the shell, the file system or eval outside a sandbox.
"""

from __future__ import annotations

import ast
import textwrap
from pathlib import Path

import pytest

from atg.analyzer import analyze_file, analyze_source
from atg.generators.robustness import (
    RobustnessTestFile,
    Unsupported,
    documented_exceptions,
    generate_robustness_tests,
    return_check_for,
    strategy_for,
)
from tests.conftest import BENCHMARK_DIR, SAFE_MODULES, run_pytest

FLOATS = (
    "st.floats(min_value=-1000000.0, max_value=1000000.0, allow_nan=False, allow_infinity=False)"
)
INTS = "st.integers(min_value=-1000, max_value=1000)"


def robust_for(code: str, module_name: str = "target") -> RobustnessTestFile:
    return generate_robustness_tests(analyze_source(textwrap.dedent(code), module_name=module_name))


# ---------------------------------------------------------------- strategies


@pytest.mark.parametrize(
    ("annotation", "expected"),
    [
        ("int", INTS),
        ("float", FLOATS),
        ("bool", "st.booleans()"),
        ("str", "st.text(max_size=50)"),
        ("bytes", "st.binary(max_size=50)"),
        ("None", "st.none()"),
        ("list[int]", f"st.lists({INTS}, max_size=20)"),
        ("List[int]", f"st.lists({INTS}, max_size=20)"),
        ("typing.List[int]", f"st.lists({INTS}, max_size=20)"),
        ("set[str]", "st.sets(st.text(max_size=50), max_size=20)"),
        ("frozenset[bool]", "st.frozensets(st.booleans(), max_size=20)"),
        ("dict[str, int]", f"st.dictionaries(st.text(max_size=50), {INTS}, max_size=20)"),
        ("tuple[int, ...]", f"st.lists({INTS}, max_size=20).map(tuple)"),
        ("tuple[int, str]", f"st.tuples({INTS}, st.text(max_size=50))"),
        ("int | None", f"st.one_of({INTS}, st.none())"),
        ("int | str | None", f"st.one_of({INTS}, st.text(max_size=50), st.none())"),
        ("Optional[bool]", "st.one_of(st.booleans(), st.none())"),
        ("typing.Optional[bool]", "st.one_of(st.booleans(), st.none())"),
        ("Union[bool, bytes]", "st.one_of(st.booleans(), st.binary(max_size=50))"),
        ("list[list[bool]]", "st.lists(st.lists(st.booleans(), max_size=20), max_size=20)"),
    ],
)
def test_strategy_for_supported_hints(annotation: str, expected: str) -> None:
    assert strategy_for(annotation) == expected


@pytest.mark.parametrize(
    "annotation",
    ["list", "sqlite3.Connection", "'Result'", "Callable[[int], int]", "list[int, str]", "list["],
)
def test_strategy_for_unsupported_hints(annotation: str) -> None:
    with pytest.raises(Unsupported):
        strategy_for(annotation)


@pytest.mark.parametrize(
    ("annotation", "expected"),
    [
        ("int", "int"),
        ("float", "(int, float)"),
        ("bool", "bool"),
        ("str", "str"),
        ("None", "type(None)"),
        ("list[int]", "list"),
        ("dict[str, int]", "dict"),
        ("typing.Tuple[int, int]", "tuple"),
        ("int | None", "(int, type(None))"),
        ("float | None", "(int, float, type(None))"),
        ("Optional[str]", "(str, type(None))"),
        ("Thing", None),
        ("Thing | None", None),
        ("list[", None),
        (None, None),
    ],
)
def test_return_check_for(annotation: str | None, expected: str | None) -> None:
    assert return_check_for(annotation) == expected


def test_documented_exceptions_in_order_without_duplicates() -> None:
    doc = "Raises ValueError if x < 0, KeyError if missing.\nAgain ValueError. Not Errors or error."
    assert documented_exceptions(doc) == ["ValueError", "KeyError"]
    assert documented_exceptions("Raises CustomException.") == ["CustomException"]
    assert documented_exceptions(None) == []


# ---------------------------------------------------------------- generated text


def test_generated_test_for_a_documented_exception() -> None:
    robust = robust_for(
        '''
        def clamp(value: int, low: int, high: int) -> int:
            """Raises ValueError if low > high."""
            return value
        '''
    )
    (test,) = robust.tests
    assert test.allowed_exceptions == ["ValueError"]
    assert test.code == (
        "@settings(max_examples=200, deadline=None, derandomize=True)\n"
        f"@given(\n    value={INTS},\n    low={INTS},\n    high={INTS},\n)\n"
        "def test_clamp_robustness(value, low, high) -> None:\n"
        "    try:\n"
        "        actual = clamp(value=value, low=low, high=high)\n"
        "    except (ValueError,):\n"
        "        return  # documented in the docstring\n"
        '    assert isinstance(actual, int), f"returned {type(actual).__name__}, declared int"\n'
    )
    assert "from target import clamp" in robust.code
    assert "from hypothesis import given, settings" in robust.code
    ast.parse(robust.code)


def test_short_given_stays_on_one_line_and_unknown_return_is_not_checked() -> None:
    robust = robust_for("def f(flag: bool) -> 'Thing':\n    return flag\n")
    (test,) = robust.tests
    assert "@given(flag=st.booleans())\n" in test.code
    assert test.code.endswith("    f(flag=flag)\n")
    assert "isinstance" not in test.code


def test_positional_only_and_variadic_parameters() -> None:
    robust = robust_for(
        "def f(a: int, /, b: str, *args: int, c: bool = True, **kw: str) -> None:\n    pass\n"
    )
    (test,) = robust.tests
    assert "actual = f(a, b=b, c=c)" in test.code
    assert "def test_f_robustness(a, b, c) -> None:" in test.code
    assert "isinstance(actual, type(None))" in test.code


@pytest.mark.parametrize(
    "returns", ["int | None", "Optional[float]", "Union[str, bytes, None]", "list[int] | None"]
)
def test_union_return_types_produce_valid_python(returns: str) -> None:
    robust = robust_for(
        f"from typing import Optional, Union\ndef f(x: int) -> {returns}:\n    pass\n"
    )
    ast.parse(robust.code)  # a broken isinstance target would be a syntax error here
    assert "isinstance(actual, (" in robust.code


def test_several_documented_exceptions() -> None:
    robust = robust_for(
        '''
        def f(x: int) -> int:
            """Raises ValueError or TypeError."""
            return x
        '''
    )
    assert "    except (ValueError, TypeError):\n" in robust.tests[0].code


def test_long_import_lines_are_wrapped() -> None:
    names = [f"function_with_a_long_name_{i}" for i in range(4)]
    robust = robust_for("\n".join(f"def {n}(x: int) -> int:\n    return x\n" for n in names))
    assert "from target import (\n    function_with_a_long_name_0,\n" in robust.code


# ---------------------------------------------------------------- skipping


def test_functions_that_cannot_be_tested_are_reported() -> None:
    robust = robust_for(
        """
        import sqlite3

        def no_hint(x):
            pass

        def connection(conn: sqlite3.Connection) -> int:
            return 0

        def no_params() -> int:
            return 1

        async def fetch(x: int) -> int:
            return x

        def ok(x: int) -> int:
            return x
        """
    )
    assert [(s.function, s.reason) for s in robust.skipped] == [
        ("no_hint", "parameter 'x' has no type hint"),
        ("connection", "no input strategy for conn: sqlite3.Connection"),
        ("no_params", "no parameters to vary"),
        ("fetch", "async functions are not supported yet"),
    ]
    assert [t.function for t in robust.tests] == ["ok"]
    assert "# Skipped: no_hint: parameter 'x' has no type hint." in robust.code


def test_unimportable_module_and_empty_module() -> None:
    bad = robust_for("def f(x: int) -> int:\n    return x\n", module_name="my-module")
    assert bad.tests == []
    assert bad.code == ""
    assert bad.skipped[0].reason == "module name 'my-module' cannot be imported"

    empty = robust_for("def f(x):\n    return x\n")
    assert empty.tests == []
    assert empty.code == ""
    assert empty.filename == "test_target_robustness.py"


# ---------------------------------------------------------------- behaviour on the benchmark


def write_safe_benchmark(folder: Path, *, fixed: bool) -> None:
    """Copy the safe benchmark modules (optionally with reference fixes) and their tests."""
    folder.mkdir()
    for name in SAFE_MODULES:
        source = (BENCHMARK_DIR / "functions" / f"{name}.py").read_text(encoding="utf-8")
        reference = BENCHMARK_DIR / "reference" / f"{name}.py"
        if fixed and reference.exists():
            # Later definitions replace the buggy ones when the module is imported.
            source += "\n\n" + reference.read_text(encoding="utf-8")
        robust = generate_robustness_tests(analyze_file(BENCHMARK_DIR / "functions" / f"{name}.py"))
        (folder / f"{name}.py").write_text(source, encoding="utf-8")
        (folder / robust.filename).write_text(robust.code, encoding="utf-8")


def test_finds_the_crashing_bugs_in_the_benchmark(tmp_path: Path) -> None:
    write_safe_benchmark(tmp_path / "buggy", fixed=False)
    result = run_pytest(tmp_path / "buggy")
    assert result.returncode == 1
    failed = sorted(
        line.split("::")[1].split()[0]
        for line in result.stdout.splitlines()
        if line.startswith("FAILED")
    )
    # BM003 divides by `new`, BM016 forgets the empty list: both crash with ZeroDivisionError.
    assert failed == ["test_average_robustness", "test_percent_change_robustness"]
    assert "2 failed, 12 passed" in result.stdout
    assert "new=0.0" in result.stdout  # Hypothesis shrinks to the minimal failing input
    assert "values=[]" in result.stdout


def test_no_false_alarms_once_the_bugs_are_fixed(tmp_path: Path) -> None:
    write_safe_benchmark(tmp_path / "fixed", fixed=True)
    result = run_pytest(tmp_path / "fixed")
    assert result.returncode == 0, result.stdout
    assert "14 passed" in result.stdout
