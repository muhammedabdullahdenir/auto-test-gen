"""Robustness test generator: Hypothesis tests built from type hints.

For each function whose parameters all have supported type hints, this writes one
property-based test that calls the function with many generated inputs and checks
two things that need no knowledge of the "right answer" (implicit oracles):

1. **No undocumented exception.** Exception types named in the docstring (for
   example "Raises ValueError if ...") are allowed; any other exception is a
   finding, reported by Hypothesis with a minimal failing input.
2. **The declared return type is respected**, at the outer level (``-> float``
   must return a number, ``-> list[int]`` a list, ``-> bool`` a bool).

Inputs are deliberately bounded (see the constants below) so that tests are fast
and cannot exhaust memory. Probing with huge inputs belongs to the security layer.
Floats exclude NaN and infinity, which most functions do not promise to handle.

Known limits: a documented exception is allowed for every input, not only under
the condition the docstring states; nested container contents are not type-checked.

Nothing here runs the target code; it only writes source text.
"""

from __future__ import annotations

import ast
import keyword
import re
from dataclasses import dataclass

from atg import __version__
from atg.analyzer import FunctionInfo, ModuleInfo, Parameter
from atg.generators import GENERATED_MARKER

HEADER_MARKER = f"{GENERATED_MARKER} robustness generator."

INT_MIN, INT_MAX = -1000, 1000
FLOAT_LIMIT = 1e6
MAX_TEXT = 50
MAX_ITEMS = 20
MAX_EXAMPLES = 200

_INDENT = "    "
_EXCEPTION_NAME = re.compile(r"\b([A-Z][A-Za-z0-9]*(?:Error|Exception))\b")

_SCALARS = {
    "int": f"st.integers(min_value={INT_MIN}, max_value={INT_MAX})",
    "float": (
        f"st.floats(min_value={-FLOAT_LIMIT}, max_value={FLOAT_LIMIT}, "
        "allow_nan=False, allow_infinity=False)"
    ),
    "bool": "st.booleans()",
    "str": f"st.text(max_size={MAX_TEXT})",
    "bytes": f"st.binary(max_size={MAX_TEXT})",
}
_RETURN_TYPES = {
    "int": "int",
    "float": "float",
    "bool": "bool",
    "str": "str",
    "bytes": "bytes",
    "list": "list",
    "List": "list",
    "dict": "dict",
    "Dict": "dict",
    "tuple": "tuple",
    "Tuple": "tuple",
    "set": "set",
    "Set": "set",
    "frozenset": "frozenset",
}
_ALIASES = {
    "List": "list",
    "Dict": "dict",
    "Tuple": "tuple",
    "Set": "set",
    "FrozenSet": "frozenset",
}


class Unsupported(Exception):
    """A type hint this generator cannot turn into a strategy or a check."""


@dataclass(frozen=True)
class RobustnessTest:
    name: str
    function: str
    allowed_exceptions: list[str]
    code: str


@dataclass(frozen=True)
class SkippedFunction:
    function: str
    reason: str


@dataclass(frozen=True)
class RobustnessTestFile:
    module_name: str
    filename: str
    tests: list[RobustnessTest]
    skipped: list[SkippedFunction]
    code: str
    """Complete file content. Empty when there is nothing to test."""


# ---------------------------------------------------------------- type hints


def _name_of(node: ast.expr) -> str | None:
    """``int`` -> "int", ``typing.List`` -> "List"; anything else -> None."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return node.attr if node.value.id == "typing" else None
    return None


def _subscript_args(node: ast.Subscript) -> list[ast.expr]:
    return list(node.slice.elts) if isinstance(node.slice, ast.Tuple) else [node.slice]


def _union_members(node: ast.expr) -> list[ast.expr] | None:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return [
            *(_union_members(node.left) or [node.left]),
            *(_union_members(node.right) or [node.right]),
        ]
    if isinstance(node, ast.Subscript):
        name = _name_of(node.value)
        if name == "Optional":
            return [*_subscript_args(node), ast.Constant(None)]
        if name == "Union":
            return _subscript_args(node)
    return None


def _strategy(node: ast.expr) -> str:
    if isinstance(node, ast.Constant) and node.value is None:
        return "st.none()"
    members = _union_members(node)
    if members is not None:
        return f"st.one_of({', '.join(_strategy(m) for m in members)})"
    name = _name_of(node)
    if name in _SCALARS:
        return _SCALARS[name]
    if isinstance(node, ast.Subscript):
        container = _ALIASES.get(_name_of(node.value) or "", _name_of(node.value))
        args = _subscript_args(node)
        if container in ("list", "set", "frozenset") and len(args) == 1:
            maker = {"list": "lists", "set": "sets", "frozenset": "frozensets"}[container]
            return f"st.{maker}({_strategy(args[0])}, max_size={MAX_ITEMS})"
        if container == "dict" and len(args) == 2:
            key, value = (_strategy(a) for a in args)
            return f"st.dictionaries({key}, {value}, max_size={MAX_ITEMS})"
        if container == "tuple":
            if len(args) == 2 and isinstance(args[1], ast.Constant) and args[1].value is Ellipsis:
                return f"st.lists({_strategy(args[0])}, max_size={MAX_ITEMS}).map(tuple)"
            return f"st.tuples({', '.join(_strategy(a) for a in args)})"
    raise Unsupported(ast.unparse(node))


def strategy_for(annotation: str) -> str:
    """Hypothesis strategy source code for a type hint, e.g. ``list[int]``."""
    try:
        node = ast.parse(annotation, mode="eval").body
    except SyntaxError as exc:
        raise Unsupported(annotation) from exc
    return _strategy(node)


def _return_types(node: ast.expr) -> list[str] | None:
    """Type names a return value may have, or None when the hint cannot be checked."""
    if isinstance(node, ast.Constant) and node.value is None:
        return ["type(None)"]
    members = _union_members(node)
    if members is not None:
        names: list[str] = []
        for member in members:
            part = _return_types(member)
            if part is None:
                return None
            names.extend(part)
        return list(dict.fromkeys(names))
    target = node.value if isinstance(node, ast.Subscript) else node
    name = _RETURN_TYPES.get(_name_of(target) or "")
    if name is None:
        return None
    # PEP 484: an int is acceptable where a float is expected.
    return ["int", "float"] if name == "float" else [name]


def return_check_for(annotation: str | None) -> str | None:
    """``isinstance`` target for a return annotation, or None when it is not checkable."""
    if annotation is None:
        return None
    try:
        node = ast.parse(annotation, mode="eval").body
    except SyntaxError:
        return None
    names = _return_types(node)
    if names is None:
        return None
    return names[0] if len(names) == 1 else f"({', '.join(names)})"


def documented_exceptions(docstring: str | None) -> list[str]:
    """Exception class names mentioned in a docstring, in order of first mention."""
    if not docstring:
        return []
    return list(dict.fromkeys(_EXCEPTION_NAME.findall(docstring)))


# ---------------------------------------------------------------- code generation


def _call(function: FunctionInfo, params: list[Parameter]) -> str:
    args = [p.name if p.kind == "positional_only" else f"{p.name}={p.name}" for p in params]
    return f"{function.name}({', '.join(args)})"


def _function_test(function: FunctionInfo) -> RobustnessTest:
    if function.is_async:
        raise Unsupported("async functions are not supported yet")
    params = [p for p in function.parameters if p.kind not in ("var_positional", "var_keyword")]
    if not params:
        raise Unsupported("no parameters to vary")
    strategies = []
    for param in params:
        if param.annotation is None:
            raise Unsupported(f"parameter {param.name!r} has no type hint")
        try:
            strategies.append(f"{param.name}={strategy_for(param.annotation)}")
        except Unsupported as exc:
            raise Unsupported(f"no input strategy for {param.name}: {exc}") from exc

    allowed = documented_exceptions(function.docstring)
    check = return_check_for(function.return_annotation)
    name = f"test_{function.name}_robustness"
    call = _call(function, params)

    lines = [f"@settings(max_examples={MAX_EXAMPLES}, deadline=None, derandomize=True)"]
    if len(", ".join(strategies)) + 8 <= 88:
        lines.append(f"@given({', '.join(strategies)})")
    else:
        lines.append("@given(")
        lines.extend(f"{_INDENT}{s}," for s in strategies)
        lines.append(")")
    lines.append(f"def {name}({', '.join(p.name for p in params)}) -> None:")
    run = f"actual = {call}" if check is not None else call
    if allowed:
        names = ", ".join(allowed) + ("," if len(allowed) == 1 else "")
        lines.append(f"{_INDENT}try:")
        lines.append(f"{_INDENT * 2}{run}")
        lines.append(f"{_INDENT}except ({names}):")
        lines.append(f"{_INDENT * 2}return  # documented in the docstring")
    else:
        lines.append(f"{_INDENT}{run}")
    if check is not None:
        lines.append(
            f"{_INDENT}assert isinstance(actual, {check}), "
            f'f"returned {{type(actual).__name__}}, declared {function.return_annotation}"'
        )
    return RobustnessTest(name, function.name, allowed, "\n".join(lines) + "\n")


def generate_robustness_tests(module: ModuleInfo) -> RobustnessTestFile:
    """Build a pytest file with one Hypothesis test per function that has usable type hints."""
    filename = f"test_{module.module_name}_robustness.py"
    if not module.module_name.isidentifier() or keyword.iskeyword(module.module_name):
        reason = f"module name {module.module_name!r} cannot be imported"
        unimportable = [SkippedFunction(f.name, reason) for f in module.functions]
        return RobustnessTestFile(module.module_name, filename, [], unimportable, "")

    tests: list[RobustnessTest] = []
    skipped: list[SkippedFunction] = []
    for function in module.functions:
        try:
            tests.append(_function_test(function))
        except Unsupported as exc:
            skipped.append(SkippedFunction(function.name, str(exc)))

    if not tests:
        return RobustnessTestFile(module.module_name, filename, tests, skipped, "")

    header = [
        HEADER_MARKER,
        f"# Source module: {module.module_name} (atg {__version__}).",
        "# One property-based test per function. Do not edit; regenerate with `atg generate`.",
        *(f"# Skipped: {s.function}: {s.reason}." for s in skipped),
        "",
        "from hypothesis import given, settings",
        "from hypothesis import strategies as st",
        "",
    ]
    names = sorted({t.function for t in tests})
    single = f"from {module.module_name} import {', '.join(names)}"
    if len(single) <= 88:
        header.append(single)
    else:
        header += [f"from {module.module_name} import (", *(f"{_INDENT}{n}," for n in names), ")"]
    code = "\n".join(header) + "\n" + "".join(f"\n\n{t.code}" for t in tests)
    return RobustnessTestFile(module.module_name, filename, tests, skipped, code)
