"""Spec test generator: turn docstring examples into pytest tests.

Docstring examples are the most trusted oracle (see the project plan): they are
the author's own statement of intended behavior. Each ``>>>`` example that checks
a result becomes one readable pytest test:

==========================  =================================================
Example in the docstring     Generated check
==========================  =================================================
``f(2)`` / ``4``             ``assert actual == 4`` (any Python literal)
``f(1)`` / ``True``          ``assert actual is True`` (also False and None)
``f(0)`` / *no output*       ``assert actual is None``
``f(x)`` / ``<Thing x>``     ``assert repr(actual) == '<Thing x>'``
``f(-1)`` / ``Traceback``    exception type and message are checked
``x = 5``                    setup line, repeated before later tests
``reset(x)`` / *no output*   ``assert actual is None``, then also repeated
==========================  =================================================

Examples this generator cannot translate faithfully (doctest directives such as
``+ELLIPSIS``, statements that print output) are reported as skipped, never
silently dropped.

Each test repeats the earlier examples that produce no output (assignments and
calls returning ``None``, such as ``reset(data)``), because later examples may
depend on their side effects. Earlier examples that check a value are not
repeated, so every test stays short.

One deliberate difference from running ``doctest`` itself: literal results are
compared by value (``2 == 2.0`` passes, where doctest compares the text).

Nothing here runs the target code; it only writes source text.
"""

from __future__ import annotations

import ast
import builtins
import keyword
from dataclasses import dataclass
from typing import Literal

from atg import __version__
from atg.analyzer import DocExample, FunctionInfo, ModuleInfo
from atg.generators import GENERATED_MARKER

TestKind = Literal["value", "none", "repr", "exception"]

HEADER_MARKER = f"{GENERATED_MARKER} spec generator."
_BUILTIN_NAMES = frozenset(dir(builtins))
_INDENT = "    "
_MAX_LINE = 88  # the default line length of black and ruff


@dataclass(frozen=True)
class GeneratedTest:
    name: str
    function: str
    example_number: int
    """1-based position of the example within the function's docstring."""
    kind: TestKind
    code: str


@dataclass(frozen=True)
class SkippedExample:
    function: str
    example_number: int
    reason: str


@dataclass(frozen=True)
class SpecTestFile:
    module_name: str
    filename: str
    tests: list[GeneratedTest]
    skipped: list[SkippedExample]
    code: str
    """Complete file content. Empty when there is nothing to test."""


def _names(tree: ast.AST) -> tuple[set[str], set[str]]:
    """Names read and names assigned anywhere in ``tree``."""
    loads: set[str] = set()
    stores: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            (loads if isinstance(node.ctx, ast.Load) else stores).add(node.id)
    return loads, stores


def _indent(text: str, level: int = 1) -> str:
    prefix = _INDENT * level
    return "\n".join(prefix + line if line.strip() else line for line in text.splitlines())


def _assignment(variable: str, expression: str) -> str:
    if "\n" not in expression:
        return f"{variable} = {expression}"
    return f"{variable} = (\n{_indent(expression)}\n)"


def _literal(want: str) -> tuple[bool, object]:
    try:
        return True, ast.literal_eval(want)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return False, None


def _exception_parts(exception: str) -> tuple[str, str]:
    head, _, message = exception.partition(":")
    return head.strip().rsplit(".", 1)[-1], message.strip()


def _comment(example: DocExample) -> list[str]:
    lines = []
    for index, line in enumerate(example.source.splitlines()):
        lines.append(("# >>> " if index == 0 else "# ... ") + line)
    lines.extend(f"# {line}" if line else "#" for line in example.want.splitlines())
    return lines


def _check(example: DocExample, variable: str) -> tuple[TestKind, list[str]]:
    """Lines that run the example and check its result."""
    if example.exception is not None:
        type_name, message = _exception_parts(example.exception)
        lines = [
            "with pytest.raises(Exception) as excinfo:",
            _indent(example.source),
            f"assert type(excinfo.value).__name__ == {type_name!r}",
        ]
        if message:
            lines.append(f"assert str(excinfo.value) == {message!r}")
        return "exception", lines

    run = _assignment(variable, example.source)
    if not example.want:
        return "none", [run, f"assert {variable} is None"]
    is_literal, value = _literal(example.want)
    if is_literal and (value is None or isinstance(value, bool)):
        return "value", [run, f"assert {variable} is {value!r}"]
    if is_literal:
        expected = example.want if "\n" not in example.want else repr(value)
        return "value", [run, f"assert {variable} == {expected}"]
    return "repr", [run, f"assert repr({variable}) == {example.want!r}"]


def _function_tests(
    function: FunctionInfo, used_names: set[str]
) -> tuple[list[GeneratedTest], list[SkippedExample], set[str], bool]:
    tests: list[GeneratedTest] = []
    skipped: list[SkippedExample] = []
    imports: set[str] = set()
    needs_pytest = False
    setup: list[str] = []
    setup_stores: set[str] = set()

    def skip(number: int, reason: str) -> None:
        skipped.append(SkippedExample(function.name, number, reason))

    for number, example in enumerate(function.examples, start=1):
        if example.directives:
            skip(number, f"doctest directive {' '.join(example.directives)} is not supported")
            continue
        try:
            tree = ast.parse(example.source)
        except SyntaxError:
            skip(number, "example source is not valid Python")
            continue

        is_expression = len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
        loads, stores = _names(tree)
        if not is_expression and example.exception is None:
            if example.want:
                skip(number, "statement with printed output is not supported")
                continue
            setup.append(example.source)
            setup_stores |= stores
            continue

        names = loads | stores | setup_stores
        variable = "actual" if "actual" not in names else "actual_value"
        kind, check = _check(example, variable)
        needs_pytest = needs_pytest or kind == "exception"
        imports |= loads - stores - setup_stores - _BUILTIN_NAMES

        base = f"test_{function.name}_example_{number}"
        name = base
        suffix = 2
        while name in used_names:
            name, suffix = f"{base}_{suffix}", suffix + 1
        used_names.add(name)

        body = [*_comment(example), *setup, *check]
        code = f"def {name}() -> None:\n" + "\n".join(_indent(line) for line in body) + "\n"
        tests.append(GeneratedTest(name, function.name, number, kind, code))
        if kind == "none":
            # A call that prints nothing is run for its side effect (e.g. ``reset(data)``),
            # so later examples may depend on it, exactly as in a doctest session.
            setup.append(example.source)
            setup_stores |= stores

    return tests, skipped, imports, needs_pytest


def generate_spec_tests(module: ModuleInfo) -> SpecTestFile:
    """Build a pytest file with one test per checkable docstring example in ``module``."""
    filename = f"test_{module.module_name}_spec.py"
    if not module.module_name.isidentifier() or keyword.iskeyword(module.module_name):
        reason = f"module name {module.module_name!r} cannot be imported"
        unimportable = [
            SkippedExample(f.name, n, reason)
            for f in module.functions
            for n in range(1, len(f.examples) + 1)
        ]
        return SpecTestFile(module.module_name, filename, [], unimportable, "")

    tests: list[GeneratedTest] = []
    skipped: list[SkippedExample] = []
    imports: set[str] = set()
    needs_pytest = False
    used_names: set[str] = set()
    for function in module.functions:
        f_tests, f_skipped, f_imports, f_pytest = _function_tests(function, used_names)
        tests += f_tests
        skipped += f_skipped
        imports |= f_imports
        needs_pytest = needs_pytest or f_pytest

    if not tests:
        return SpecTestFile(module.module_name, filename, tests, skipped, "")

    header = [
        HEADER_MARKER,
        f"# Source module: {module.module_name} (atg {__version__}).",
        "# One test per docstring example. Do not edit; regenerate with `atg generate`.",
    ]
    header += [f"# Skipped: {s.function} example {s.example_number}: {s.reason}." for s in skipped]
    lines = [*header, ""]
    if needs_pytest:
        lines.append("import pytest")
        lines.append("")
    if imports:
        names = sorted(imports)
        single = f"from {module.module_name} import {', '.join(names)}"
        if len(single) <= _MAX_LINE:
            lines.append(single)
        else:
            lines.append(f"from {module.module_name} import (")
            lines.extend(f"{_INDENT}{name}," for name in names)
            lines.append(")")
    code = "\n".join(lines) + "\n" + "".join(f"\n\n{test.code}" for test in tests)
    return SpecTestFile(module.module_name, filename, tests, skipped, code)
