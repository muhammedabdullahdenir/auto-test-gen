"""Loading and validating the benchmark answer key.

The answer key lists every benchmark function together with the ground truth
about it: correct, a planted logic bug (with a counterexample), or a planted
vulnerability (with its class). The test generator must never read this file;
only the evaluation step does.

Validation inspects source files with ``ast`` and never imports or runs the
benchmark code, because some of it is deliberately unsafe.
"""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, cast

Category = Literal["correct", "logic_bug", "vulnerability"]
CATEGORIES: frozenset[str] = frozenset({"correct", "logic_bug", "vulnerability"})
VULN_CLASSES: frozenset[str] = frozenset(
    {"sql_injection", "command_injection", "path_traversal", "unsafe_eval", "resource_exhaustion"}
)
SUPPORTED_SCHEMA = 1


class AnswerKeyError(ValueError):
    """The answer key is malformed or does not match the benchmark files."""


@dataclass(frozen=True)
class Counterexample:
    args: list[Any]
    expected: Any


@dataclass(frozen=True)
class Entry:
    id: str
    module: str
    function: str
    category: Category
    description: str
    bug_type: str | None = None
    vuln_class: str | None = None
    counterexample: Counterexample | None = None
    bandit_ids: list[str] = field(default_factory=list)


def _require(raw: dict[str, Any], key: str, where: str) -> Any:
    if key not in raw:
        raise AnswerKeyError(f"{where}: missing field '{key}'")
    return raw[key]


def _parse_entry(raw: dict[str, Any], index: int) -> Entry:
    where = f"entry #{index}"
    entry_id = str(_require(raw, "id", where))
    where = f"entry {entry_id}"
    category = str(_require(raw, "category", where))
    if category not in CATEGORIES:
        raise AnswerKeyError(f"{where}: unknown category '{category}'")

    counterexample = None
    bug_type = raw.get("bug_type")
    vuln_class = raw.get("vuln_class")
    bandit_ids = [str(b) for b in raw.get("bandit_ids", [])]

    if category == "logic_bug":
        if not bug_type:
            raise AnswerKeyError(f"{where}: logic_bug needs 'bug_type'")
        ce = _require(raw, "counterexample", where)
        if not isinstance(ce, dict) or "args" not in ce or "expected" not in ce:
            raise AnswerKeyError(f"{where}: counterexample needs 'args' and 'expected'")
        if not isinstance(ce["args"], list):
            raise AnswerKeyError(f"{where}: counterexample 'args' must be a list")
        counterexample = Counterexample(args=ce["args"], expected=ce["expected"])
    elif category == "vulnerability":
        if vuln_class not in VULN_CLASSES:
            raise AnswerKeyError(f"{where}: vuln_class must be one of {sorted(VULN_CLASSES)}")
    elif bug_type or vuln_class or "counterexample" in raw:
        raise AnswerKeyError(f"{where}: a 'correct' entry must not describe a bug")

    return Entry(
        id=entry_id,
        module=str(_require(raw, "module", where)),
        function=str(_require(raw, "function", where)),
        category=cast(Category, category),
        description=str(_require(raw, "description", where)),
        bug_type=bug_type,
        vuln_class=vuln_class,
        counterexample=counterexample,
        bandit_ids=bandit_ids,
    )


def load_answer_key(path: Path) -> list[Entry]:
    """Parse the answer key and check its internal consistency."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AnswerKeyError(f"{path}: invalid JSON ({exc})") from exc

    if data.get("schema_version") != SUPPORTED_SCHEMA:
        raise AnswerKeyError(f"{path}: schema_version must be {SUPPORTED_SCHEMA}")
    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise AnswerKeyError(f"{path}: 'entries' must be a non-empty list")

    entries = [_parse_entry(raw, i) for i, raw in enumerate(raw_entries)]

    seen_ids: set[str] = set()
    seen_targets: set[tuple[str, str]] = set()
    for entry in entries:
        if entry.id in seen_ids:
            raise AnswerKeyError(f"duplicate id {entry.id}")
        target = (entry.module, entry.function)
        if target in seen_targets:
            raise AnswerKeyError(f"{entry.id}: {entry.module}.{entry.function} listed twice")
        seen_ids.add(entry.id)
        seen_targets.add(target)
    return entries


def defined_functions(source_file: Path) -> set[str]:
    """Names of top-level functions in a file, found without importing it."""
    tree = ast.parse(source_file.read_text(encoding="utf-8"), filename=str(source_file))
    return {
        node.name for node in tree.body if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }


def check_files(entries: list[Entry], benchmark_dir: Path) -> list[str]:
    """Return a list of problems linking the key to the benchmark files (empty = fine)."""
    problems: list[str] = []
    functions_dir = benchmark_dir / "functions"
    reference_dir = benchmark_dir / "reference"
    for entry in entries:
        source = functions_dir / f"{entry.module}.py"
        if not source.is_file():
            problems.append(f"{entry.id}: missing file {source}")
            continue
        if entry.function not in defined_functions(source):
            problems.append(f"{entry.id}: {entry.function} not defined in {source.name}")
        if entry.category == "logic_bug":
            reference = reference_dir / f"{entry.module}.py"
            if not reference.is_file():
                problems.append(f"{entry.id}: missing reference file {reference}")
            elif entry.function not in defined_functions(reference):
                problems.append(f"{entry.id}: {entry.function} not in reference {reference.name}")
    return problems
