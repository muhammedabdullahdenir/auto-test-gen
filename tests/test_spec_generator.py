"""Tests for atg.generators.spec.

Besides checking the generated text, these tests *run* the generated tests in a
separate pytest process: they must pass on code that matches its docstring and
fail on code that does not. That is the property that makes the generator useful.
"""

from __future__ import annotations

import ast
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from typer.testing import CliRunner

from atg import cli
from atg.analyzer import analyze_path, analyze_source
from atg.generators.spec import HEADER_MARKER, SpecTestFile, generate_spec_tests
from tests.conftest import BENCHMARK_DIR

runner = CliRunner()


def spec_for(code: str, module_name: str = "target") -> SpecTestFile:
    return generate_spec_tests(analyze_source(textwrap.dedent(code), module_name=module_name))


def run_pytest(folder: Path) -> subprocess.CompletedProcess[str]:
    """Run pytest on ``folder`` in a fresh process with no project configuration."""
    (folder / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(folder)],
        cwd=folder,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


# One module that exercises every kind of generated check.
SPEC_MODULE = '''
class Box:
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"<Box {self.value}>"


def double(x):
    """
    >>> double(2)
    4
    >>> double(
    ...     "ab"
    ... )
    'abab'
    """
    return x * 2


def is_even(n):
    """
    >>> is_even(4)
    True
    >>> is_even(3)
    False
    """
    return n % 2 == 0


def reset(items):
    """
    >>> data = [1, 2]
    >>> reset(data)
    >>> data
    []
    """
    items.clear()


def make_box(value):
    """
    >>> make_box(3)
    <Box 3>
    """
    return Box(value)


def parse_age(text):
    """
    >>> parse_age("-1")
    Traceback (most recent call last):
        ...
    ValueError: age must not be negative
    >>> parse_age(None)
    Traceback (most recent call last):
        ...
    TypeError: int() argument must be a string, a bytes-like object or a real number, not 'NoneType'
    """
    age = int(text)
    if age < 0:
        raise ValueError("age must not be negative")
    return age
'''

# The same functions, each breaking the promise in its docstring.
BROKEN_MODULE = """
class Box:
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"<Box value={self.value}>"


def double(x):
    return x * 3


def is_even(n):
    return n % 2 == 1


def reset(items):
    return None


def make_box(value):
    return Box(value)


def parse_age(text):
    if text is None:
        raise ValueError("no text")
    return int(text)
"""


# ---------------------------------------------------------------- generated text


def test_each_example_becomes_the_right_kind_of_check() -> None:
    spec = generate_spec_tests(analyze_source(SPEC_MODULE, module_name="target"))
    kinds = {(t.function, t.example_number): t.kind for t in spec.tests}
    assert kinds == {
        ("double", 1): "value",
        ("double", 2): "value",
        ("is_even", 1): "value",
        ("is_even", 2): "value",
        ("reset", 2): "none",
        ("reset", 3): "value",
        ("make_box", 1): "repr",
        ("parse_age", 1): "exception",
        ("parse_age", 2): "exception",
    }
    assert spec.skipped == []
    ast.parse(spec.code)  # the file is valid Python


def test_generated_code_is_readable() -> None:
    spec = generate_spec_tests(analyze_source(SPEC_MODULE, module_name="target"))
    code = {t.name: t.code for t in spec.tests}
    assert code["test_double_example_1"] == (
        "def test_double_example_1() -> None:\n"
        "    # >>> double(2)\n"
        "    # 4\n"
        "    actual = double(2)\n"
        "    assert actual == 4\n"
    )
    assert "    assert actual is True\n" in code["test_is_even_example_1"]
    assert "    assert repr(actual) == '<Box 3>'\n" in code["test_make_box_example_1"]
    assert code["test_parse_age_example_1"].endswith(
        "    with pytest.raises(Exception) as excinfo:\n"
        '        parse_age("-1")\n'
        "    assert type(excinfo.value).__name__ == 'ValueError'\n"
        "    assert str(excinfo.value) == 'age must not be negative'\n"
    )


def test_multi_line_example_source_is_wrapped() -> None:
    spec = generate_spec_tests(analyze_source(SPEC_MODULE, module_name="target"))
    code = {t.name: t.code for t in spec.tests}["test_double_example_2"]
    assert '    actual = (\n        double(\n            "ab"\n        )\n    )\n' in code


def test_setup_statements_are_repeated_and_not_imported() -> None:
    spec = generate_spec_tests(analyze_source(SPEC_MODULE, module_name="target"))
    code = {t.name: t.code for t in spec.tests}["test_reset_example_3"]
    assert "    data = [1, 2]\n    reset(data)\n    actual = data\n" in code
    # Box is never named in an example, so it is not imported.
    assert "from target import double, is_even, make_box, parse_age, reset\n" in spec.code
    assert "import pytest" in spec.code


def test_imports_skip_builtins_and_local_names() -> None:
    spec = spec_for(
        '''
        def f(xs):
            """
            >>> sorted(f([3, 1]))
            [1, 3]
            >>> [y for y in f([2])]
            [2]
            """
            return xs
        '''
    )
    assert "from target import f\n" in spec.code
    assert "import pytest" not in spec.code


def test_example_using_only_builtins_needs_no_import() -> None:
    spec = spec_for('def f():\n    """\n    >>> len("ab")\n    2\n    """\n')
    assert len(spec.tests) == 1
    assert "import" not in spec.code


def test_long_import_lines_are_wrapped() -> None:
    names = [f"function_with_a_long_name_{i}" for i in range(4)]
    code = "\n".join(f'def {n}():\n    """\n    >>> {n}()\n    """\n' for n in names)
    spec = spec_for(code)
    assert "from target import (\n    function_with_a_long_name_0,\n" in spec.code


def test_dotted_exception_name_and_exception_without_message() -> None:
    spec = spec_for(
        '''
        def f():
            """
            >>> f()
            Traceback (most recent call last):
            mymodule.CustomError
            """
        '''
    )
    (test,) = spec.tests
    assert "assert type(excinfo.value).__name__ == 'CustomError'" in test.code
    assert "str(excinfo.value)" not in test.code


def test_multi_line_literal_result_is_compared_by_value() -> None:
    spec = spec_for(
        '''
        def f():
            """
            >>> f()
            [1,
             2]
            """
            return [1, 2]
        '''
    )
    assert "    assert actual == [1, 2]\n" in spec.tests[0].code


def test_result_variable_does_not_shadow_example_names() -> None:
    spec = spec_for(
        '''
        def f(x):
            """
            >>> actual = 3
            >>> f(actual)
            3
            """
            return x
        '''
    )
    assert "actual_value = f(actual)" in spec.tests[0].code


def test_duplicate_function_names_get_unique_test_names() -> None:
    example = '    """\n    >>> f()\n    1\n    """\n    return 1\n'
    spec = spec_for(f"def f():\n{example}\ndef f():\n{example}")
    assert [t.name for t in spec.tests] == ["test_f_example_1", "test_f_example_1_2"]


# ---------------------------------------------------------------- skipping


def test_unsupported_examples_are_reported_not_dropped() -> None:
    spec = spec_for(
        '''
        def f():
            """
            >>> f()  # doctest: +ELLIPSIS
            [1, ...]
            >>> for i in range(2):
            ...     print(i)
            0
            1
            >>> def broken(
            1
            >>> f()
            [1, 2]
            """
            return [1, 2]
        '''
    )
    assert [(s.example_number, s.reason) for s in spec.skipped] == [
        (1, "doctest directive +ELLIPSIS is not supported"),
        (2, "statement with printed output is not supported"),
        (3, "example source is not valid Python"),
    ]
    assert [t.example_number for t in spec.tests] == [4]
    assert "# Skipped: f example 1: doctest directive +ELLIPSIS is not supported." in spec.code


def test_unimportable_module_name_is_reported() -> None:
    spec = spec_for('def f():\n    """\n    >>> f()\n    """\n', module_name="my-module")
    assert spec.tests == []
    assert spec.code == ""
    assert spec.skipped[0].reason == "module name 'my-module' cannot be imported"


def test_module_without_examples_produces_no_file() -> None:
    spec = spec_for('def f():\n    """No examples."""\n')
    assert spec.tests == []
    assert spec.code == ""
    assert spec.filename == "test_target_spec.py"


# ---------------------------------------------------------------- behaviour


def write_case(folder: Path, module_source: str) -> None:
    folder.mkdir()
    spec = generate_spec_tests(analyze_source(SPEC_MODULE, module_name="target"))
    (folder / "target.py").write_text(module_source, encoding="utf-8")
    (folder / spec.filename).write_text(spec.code, encoding="utf-8")


def test_generated_tests_pass_on_code_that_keeps_its_promises(tmp_path: Path) -> None:
    write_case(tmp_path / "good", SPEC_MODULE)
    result = run_pytest(tmp_path / "good")
    assert result.returncode == 0, result.stdout
    assert "9 passed" in result.stdout


def test_generated_tests_fail_on_code_that_breaks_its_promises(tmp_path: Path) -> None:
    write_case(tmp_path / "bad", BROKEN_MODULE)
    result = run_pytest(tmp_path / "bad")
    assert result.returncode == 1
    # double x2, is_even x2, reset (returns None but data not cleared), make_box repr,
    # parse_age wrong message and wrong exception type. reset example 2 still passes.
    assert "8 failed, 1 passed" in result.stdout


def test_benchmark_examples_all_become_passing_tests(tmp_path: Path) -> None:
    modules = analyze_path(BENCHMARK_DIR / "functions")
    total_examples = sum(len(f.examples) for m in modules for f in m.functions)
    out = tmp_path / "generated"
    out.mkdir()
    generated = 0
    for module in modules:
        spec = generate_spec_tests(module)
        assert spec.skipped == [], module.module_name
        generated += len(spec.tests)
        if spec.tests:
            (out / spec.filename).write_text(spec.code, encoding="utf-8")
    assert generated == total_examples == 30
    (out / "conftest.py").write_text(
        f"import sys\nsys.path.insert(0, {str(BENCHMARK_DIR / 'functions')!r})\n", encoding="utf-8"
    )
    result = run_pytest(out)
    assert result.returncode == 0, result.stdout
    assert "30 passed" in result.stdout


# ---------------------------------------------------------------- CLI


def test_cli_generate_writes_files_and_runs(tmp_path: Path) -> None:
    out = tmp_path / "out"
    result = runner.invoke(
        cli.app, ["generate", str(BENCHMARK_DIR / "functions"), "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert "30 test(s) written, 0 example(s) skipped." in result.output
    assert "network: no docstring examples to turn into tests" in result.output
    assert "Running them executes the target code" in result.output
    files = sorted(p.name for p in out.glob("*.py"))
    assert "conftest.py" in files
    assert "test_math_utils_spec.py" in files
    assert run_pytest(out).returncode == 0


def test_cli_generate_replaces_only_its_own_old_files(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    (out / "test_old_spec.py").write_text(f"{HEADER_MARKER}\n# stale\n", encoding="utf-8")
    (out / "my_notes.py").write_text("# written by a person\n", encoding="utf-8")
    result = runner.invoke(
        cli.app, ["generate", str(BENCHMARK_DIR / "functions" / "search.py"), "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert not (out / "test_old_spec.py").exists()
    assert (out / "my_notes.py").exists()
    assert (out / "test_search_spec.py").exists()
    conftest = (out / "conftest.py").read_text(encoding="utf-8")
    assert str((BENCHMARK_DIR / "functions").resolve()) in conftest


def test_cli_generate_reports_skipped_examples(tmp_path: Path) -> None:
    target = tmp_path / "m.py"
    target.write_text(
        'def f():\n    """\n    >>> f()  # doctest: +SKIP\n    1\n    """\n', encoding="utf-8"
    )
    result = runner.invoke(cli.app, ["generate", str(target), "--out", str(tmp_path / "out")])
    assert result.exit_code == 0, result.output
    assert "skipped f example 1: doctest directive +SKIP is not supported" in result.output
    assert "0 test(s) written, 1 example(s) skipped." in result.output
    assert not (tmp_path / "out" / "conftest.py").exists()


def test_cli_generate_reports_errors(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["generate", str(tmp_path / "missing")])
    assert result.exit_code == 1
    assert "no such file or folder" in result.output


@pytest.mark.parametrize("name", ["class", "1st"])
def test_keyword_or_invalid_module_names_are_rejected(name: str) -> None:
    spec = spec_for('def f():\n    """\n    >>> f()\n    """\n', module_name=name)
    assert spec.tests == []
