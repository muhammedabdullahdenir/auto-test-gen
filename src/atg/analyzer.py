"""Static analysis of target Python files.

The analyzer reads source code with :mod:`ast` and extracts everything the test
generators need: each top-level function's signature, type hints, docstring and
the ``>>>`` examples inside that docstring.

It never imports or executes the code it analyzes (decision D5): target code may
be buggy or deliberately unsafe, and running it belongs only to the sandboxed
runner.
"""

from __future__ import annotations

import ast
import doctest
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

ParamKind = Literal[
    "positional_only", "positional_or_keyword", "var_positional", "keyword_only", "var_keyword"
]


class AnalyzerError(ValueError):
    """A target file cannot be analyzed (for example, it has a syntax error)."""


@dataclass(frozen=True)
class Parameter:
    name: str
    kind: ParamKind
    annotation: str | None = None
    default: str | None = None

    @property
    def required(self) -> bool:
        """True if a caller must supply this parameter."""
        return self.default is None and self.kind not in ("var_positional", "var_keyword")


@dataclass(frozen=True)
class DocExample:
    """One ``>>>`` example from a docstring, as written (never executed here)."""

    source: str
    want: str
    exception: str | None
    lineno: int
    directives: list[str] = field(default_factory=list)
    """Doctest option directives on the example, e.g. ``["+ELLIPSIS"]``."""


@dataclass(frozen=True)
class FunctionInfo:
    name: str
    lineno: int
    is_async: bool
    parameters: list[Parameter]
    return_annotation: str | None
    docstring: str | None
    examples: list[DocExample] = field(default_factory=list)

    @property
    def is_public(self) -> bool:
        return not self.name.startswith("_")

    @property
    def has_complete_type_hints(self) -> bool:
        """True if every parameter and the return value are annotated."""
        annotated = all(p.annotation is not None for p in self.parameters)
        return annotated and self.return_annotation is not None


@dataclass(frozen=True)
class ModuleInfo:
    path: Path
    module_name: str
    functions: list[FunctionInfo]

    def get(self, name: str) -> FunctionInfo:
        for function in self.functions:
            if function.name == name:
                return function
        raise KeyError(f"{name} is not a top-level function of {self.module_name}")


_PARSER = doctest.DocTestParser()
_FLAG_NAMES = {flag: name for name, flag in doctest.OPTIONFLAGS_BY_NAME.items()}


def _directives(options: dict[int, bool]) -> list[str]:
    return sorted(
        ("+" if enabled else "-") + _FLAG_NAMES[flag] for flag, enabled in options.items()
    )


def _unparse(node: ast.expr | None) -> str | None:
    return None if node is None else ast.unparse(node)


def _parameters(args: ast.arguments) -> list[Parameter]:
    params: list[Parameter] = []

    positional = [*args.posonlyargs, *args.args]
    # Defaults belong to the *last* positional parameters.
    first_default = len(positional) - len(args.defaults)
    for index, arg in enumerate(positional):
        kind: ParamKind = (
            "positional_only" if index < len(args.posonlyargs) else "positional_or_keyword"
        )
        default = args.defaults[index - first_default] if index >= first_default else None
        params.append(Parameter(arg.arg, kind, _unparse(arg.annotation), _unparse(default)))

    if args.vararg is not None:
        params.append(
            Parameter(args.vararg.arg, "var_positional", _unparse(args.vararg.annotation))
        )

    for arg, kw_default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        params.append(
            Parameter(arg.arg, "keyword_only", _unparse(arg.annotation), _unparse(kw_default))
        )

    if args.kwarg is not None:
        params.append(Parameter(args.kwarg.arg, "var_keyword", _unparse(args.kwarg.annotation)))

    return params


def _examples(docstring: str | None, name: str) -> list[DocExample]:
    if not docstring:
        return []
    try:
        parsed = _PARSER.get_examples(docstring, name=name)
    except ValueError as exc:  # malformed doctest syntax, e.g. bad indentation
        raise AnalyzerError(f"{name}: malformed docstring example ({exc})") from exc
    return [
        DocExample(
            source=example.source.rstrip("\n"),
            want=example.want.rstrip("\n"),
            exception=example.exc_msg.rstrip("\n") if example.exc_msg else None,
            lineno=example.lineno,
            directives=_directives(example.options),
        )
        for example in parsed
    ]


def _function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionInfo:
    docstring = ast.get_docstring(node)
    return FunctionInfo(
        name=node.name,
        lineno=node.lineno,
        is_async=isinstance(node, ast.AsyncFunctionDef),
        parameters=_parameters(node.args),
        return_annotation=_unparse(node.returns),
        docstring=docstring,
        examples=_examples(docstring, node.name),
    )


def analyze_source(source: str, *, module_name: str, path: Path | None = None) -> ModuleInfo:
    """Analyze Python source text. Only top-level functions are collected."""
    try:
        tree = ast.parse(source, filename=str(path or module_name))
    except SyntaxError as exc:
        raise AnalyzerError(
            f"{path or module_name}: syntax error on line {exc.lineno}: {exc.msg}"
        ) from exc
    functions = [
        _function(node)
        for node in tree.body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    ]
    return ModuleInfo(
        path=path or Path(f"{module_name}.py"), module_name=module_name, functions=functions
    )


def analyze_file(path: Path) -> ModuleInfo:
    """Analyze one ``.py`` file."""
    try:
        source = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise AnalyzerError(f"{path}: not valid UTF-8 text") from exc
    return analyze_source(source, module_name=path.stem, path=path)


def analyze_path(path: Path) -> list[ModuleInfo]:
    """Analyze a ``.py`` file, or every ``.py`` file directly inside a folder (sorted)."""
    if path.is_file():
        if path.suffix != ".py":
            raise AnalyzerError(f"{path}: not a Python file")
        return [analyze_file(path)]
    if path.is_dir():
        return [analyze_file(file) for file in sorted(path.glob("*.py"))]
    raise AnalyzerError(f"{path}: no such file or folder")
