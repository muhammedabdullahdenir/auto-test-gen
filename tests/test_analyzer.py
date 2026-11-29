"""Tests for atg.analyzer: signatures, type hints, docstring examples, safety."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest
from typer.testing import CliRunner

from atg import cli
from atg.analyzer import AnalyzerError, Parameter, analyze_file, analyze_path, analyze_source
from atg.benchmark import load_answer_key
from tests.conftest import BENCHMARK_DIR

runner = CliRunner()


# ---------------------------------------------------------------- signatures


def test_every_parameter_kind_and_default() -> None:
    module = analyze_source(
        "def f(a, b: int, /, c: str = 'x', *args: int, d, e: bool = True, **kw: str) -> None:\n"
        "    pass\n",
        module_name="m",
    )
    assert module.get("f").parameters == [
        Parameter("a", "positional_only"),
        Parameter("b", "positional_only", "int"),
        Parameter("c", "positional_or_keyword", "str", "'x'"),
        Parameter("args", "var_positional", "int"),
        Parameter("d", "keyword_only"),
        Parameter("e", "keyword_only", "bool", "True"),
        Parameter("kw", "var_keyword", "str"),
    ]


def test_defaults_attach_to_the_last_positional_parameters() -> None:
    function = analyze_source("def f(a, b=1, c=2):\n    pass\n", module_name="m").get("f")
    assert [(p.name, p.default) for p in function.parameters] == [
        ("a", None),
        ("b", "1"),
        ("c", "2"),
    ]


def test_required_parameters() -> None:
    module = analyze_source("def f(a, b=1, *args, c, d=2, **kw):\n    pass\n", module_name="m")
    required = [p.name for p in module.get("f").parameters if p.required]
    assert required == ["a", "c"]


def test_complex_annotations_are_kept_as_written() -> None:
    module = analyze_source(
        "def f(x: list[int] | None, y: dict[str, tuple[int, ...]]) -> 'Result':\n    pass\n",
        module_name="m",
    )
    function = module.get("f")
    assert [p.annotation for p in function.parameters] == [
        "list[int] | None",
        "dict[str, tuple[int, ...]]",
    ]
    assert function.return_annotation == "'Result'"


def test_type_hint_completeness() -> None:
    module = analyze_source(
        "def full(a: int) -> int:\n    return a\n"
        "def no_return(a: int):\n    return a\n"
        "def no_param(a) -> int:\n    return a\n",
        module_name="m",
    )
    assert module.get("full").has_complete_type_hints
    assert not module.get("no_return").has_complete_type_hints
    assert not module.get("no_param").has_complete_type_hints


# ---------------------------------------------------------------- which functions


def test_only_top_level_functions_are_collected() -> None:
    module = analyze_source(
        textwrap.dedent(
            """
            def outer():
                def inner():
                    pass

            class C:
                def method(self):
                    pass

            async def fetch() -> None:
                pass

            def _helper():
                pass
            """
        ),
        module_name="m",
    )
    assert [f.name for f in module.functions] == ["outer", "fetch", "_helper"]
    assert module.get("fetch").is_async
    assert not module.get("_helper").is_public


def test_get_unknown_function_raises() -> None:
    module = analyze_source("def f():\n    pass\n", module_name="m")
    with pytest.raises(KeyError, match="g is not a top-level function of m"):
        module.get("g")


# ---------------------------------------------------------------- docstrings


def test_docstring_examples_are_extracted() -> None:
    module = analyze_source(
        textwrap.dedent(
            '''
            def f(x):
                """Double x.

                >>> f(2)
                4
                >>> f(
                ...     3
                ... )
                6
                >>> f(None)
                Traceback (most recent call last):
                    ...
                TypeError: bad operand
                """
            '''
        ),
        module_name="m",
    )
    function = module.get("f")
    assert function.docstring is not None
    assert function.docstring.startswith("Double x.")
    assert [(e.source, e.want, e.exception) for e in function.examples] == [
        ("f(2)", "4", None),
        ("f(\n    3\n)", "6", None),
        (
            "f(None)",
            "Traceback (most recent call last):\n    ...\nTypeError: bad operand",
            "TypeError: bad operand",
        ),
    ]
    assert function.examples[0].lineno == 2


def test_doctest_directives_are_recorded() -> None:
    source = (
        "def f():\n"
        '    """\n'
        "    >>> f()  # doctest: +ELLIPSIS, -NORMALIZE_WHITESPACE\n"
        "    [1, ...]\n"
        "    >>> f()  # doctest: +SKIP\n"
        "    0\n"
        '    """\n'
    )
    examples = analyze_source(source, module_name="m").get("f").examples
    assert examples[0].directives == ["+ELLIPSIS", "-NORMALIZE_WHITESPACE"]
    assert examples[1].directives == ["+SKIP"]


def test_function_without_docstring() -> None:
    module = analyze_source("def f():\n    return 1\n", module_name="m")
    assert module.get("f").docstring is None
    assert module.get("f").examples == []


def test_docstring_without_examples() -> None:
    module = analyze_source('def f():\n    """Just prose."""\n', module_name="m")
    assert module.get("f").examples == []


def test_malformed_docstring_example_is_reported() -> None:
    source = 'def f():\n    """\n    >>>f(1)\n    1\n    """\n'
    with pytest.raises(AnalyzerError, match="f: malformed docstring example"):
        analyze_source(source, module_name="m")


# ---------------------------------------------------------------- files and safety


def test_code_is_never_executed(tmp_path: Path) -> None:
    target = tmp_path / "danger.py"
    marker = tmp_path / "executed.txt"
    target.write_text(
        f"open({str(marker)!r}, 'w').write('ran')\n"
        "raise SystemExit('module body ran')\n"
        "def f(x: int) -> int:\n    return x\n",
        encoding="utf-8",
    )
    module = analyze_file(target)
    assert [f.name for f in module.functions] == ["f"]
    assert not marker.exists()


def test_syntax_error_is_reported_with_line(tmp_path: Path) -> None:
    target = tmp_path / "broken.py"
    target.write_text("def f(:\n    pass\n", encoding="utf-8")
    with pytest.raises(AnalyzerError, match="syntax error on line 1"):
        analyze_file(target)


def test_non_utf8_file_is_reported(tmp_path: Path) -> None:
    target = tmp_path / "latin.py"
    target.write_bytes(b"# \xff\xfe\ndef f():\n    pass\n")
    with pytest.raises(AnalyzerError, match="not valid UTF-8"):
        analyze_file(target)


def test_analyze_path_file_folder_and_errors(tmp_path: Path) -> None:
    (tmp_path / "b.py").write_text("def b():\n    pass\n", encoding="utf-8")
    (tmp_path / "a.py").write_text("def a():\n    pass\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("not python", encoding="utf-8")

    assert [m.module_name for m in analyze_path(tmp_path)] == ["a", "b"]
    assert [m.module_name for m in analyze_path(tmp_path / "a.py")] == ["a"]
    with pytest.raises(AnalyzerError, match="not a Python file"):
        analyze_path(tmp_path / "notes.txt")
    with pytest.raises(AnalyzerError, match="no such file or folder"):
        analyze_path(tmp_path / "missing")


# ---------------------------------------------------------------- the real benchmark


def test_finds_every_benchmark_function_with_full_type_hints() -> None:
    modules = {m.module_name: m for m in analyze_path(BENCHMARK_DIR / "functions")}
    entries = load_answer_key(BENCHMARK_DIR / "answer_key.json")
    found = {(name, f.name) for name, m in modules.items() for f in m.functions}
    assert {(e.module, e.function) for e in entries} == found
    for entry in entries:
        function = modules[entry.module].get(entry.function)
        assert function.has_complete_type_hints, entry.id
        assert function.docstring, entry.id
        if entry.category == "correct":
            assert function.examples, f"{entry.id} has no docstring examples"


# ---------------------------------------------------------------- CLI


def test_cli_analyze_text_output() -> None:
    result = runner.invoke(cli.app, ["analyze", str(BENCHMARK_DIR / "functions" / "math_utils.py")])
    assert result.exit_code == 0, result.output
    assert "def safe_divide(a: float, b: float, default: float = 0.0) -> float" in result.output
    assert "full type hints, docstring, 2 example(s)" in result.output
    assert "1 file(s), 3 function(s)." in result.output


def test_cli_analyze_signature_variants(tmp_path: Path) -> None:
    target = tmp_path / "m.py"
    target.write_text("async def g(*args, **kw):\n    pass\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["analyze", str(target)])
    assert "async def g(*args, **kw)" in result.output
    assert "missing type hints, no docstring, 0 example(s)" in result.output


def test_cli_analyze_json_output() -> None:
    result = runner.invoke(
        cli.app, ["analyze", "--json", str(BENCHMARK_DIR / "functions" / "search.py")]
    )
    assert result.exit_code == 0, result.output
    (module,) = json.loads(result.output)
    assert module["module_name"] == "search"
    function = module["functions"][0]
    assert function["name"] == "binary_search"
    assert [p["annotation"] for p in function["parameters"]] == ["list[int]", "int"]
    assert function["examples"][0] == {
        "source": "binary_search([1, 3, 5], 3)",
        "want": "1",
        "exception": None,
        "lineno": 4,
        "directives": [],
    }


def test_cli_analyze_reports_errors(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["analyze", str(tmp_path / "missing.py")])
    assert result.exit_code == 1
    assert "no such file or folder" in result.output
