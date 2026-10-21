"""Unit tests for atg.benchmark: the loader must reject every malformed key."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from atg.benchmark import AnswerKeyError, check_files, defined_functions, load_answer_key

GOOD_ENTRY: dict[str, Any] = {
    "id": "X1",
    "module": "m",
    "function": "f",
    "category": "correct",
    "description": "ok",
}


def write_key(tmp_path: Path, entries: list[dict[str, Any]], schema: int = 1) -> Path:
    path = tmp_path / "answer_key.json"
    path.write_text(json.dumps({"schema_version": schema, "entries": entries}), encoding="utf-8")
    return path


def test_loads_valid_key(tmp_path: Path) -> None:
    entries = load_answer_key(write_key(tmp_path, [GOOD_ENTRY]))
    assert entries[0].id == "X1"
    assert entries[0].category == "correct"


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({**GOOD_ENTRY, "category": "weird"}, "unknown category"),
        ({k: v for k, v in GOOD_ENTRY.items() if k != "function"}, "missing field 'function'"),
        ({**GOOD_ENTRY, "category": "logic_bug"}, "needs 'bug_type'"),
        (
            {**GOOD_ENTRY, "category": "logic_bug", "bug_type": "x"},
            "missing field 'counterexample'",
        ),
        (
            {**GOOD_ENTRY, "category": "logic_bug", "bug_type": "x", "counterexample": {"args": 1}},
            "needs 'args' and 'expected'",
        ),
        (
            {
                **GOOD_ENTRY,
                "category": "logic_bug",
                "bug_type": "x",
                "counterexample": {"args": 1, "expected": 2},
            },
            "must be a list",
        ),
        ({**GOOD_ENTRY, "category": "vulnerability", "vuln_class": "magic"}, "vuln_class"),
        ({**GOOD_ENTRY, "bug_type": "x"}, "must not describe a bug"),
    ],
)
def test_rejects_malformed_entry(tmp_path: Path, entry: dict[str, Any], message: str) -> None:
    with pytest.raises(AnswerKeyError, match=message):
        load_answer_key(write_key(tmp_path, [entry]))


def test_rejects_duplicate_id(tmp_path: Path) -> None:
    second = {**GOOD_ENTRY, "function": "g"}
    with pytest.raises(AnswerKeyError, match="duplicate id"):
        load_answer_key(write_key(tmp_path, [GOOD_ENTRY, second]))


def test_rejects_same_function_twice(tmp_path: Path) -> None:
    second = {**GOOD_ENTRY, "id": "X2"}
    with pytest.raises(AnswerKeyError, match="listed twice"):
        load_answer_key(write_key(tmp_path, [GOOD_ENTRY, second]))


def test_rejects_wrong_schema(tmp_path: Path) -> None:
    with pytest.raises(AnswerKeyError, match="schema_version"):
        load_answer_key(write_key(tmp_path, [GOOD_ENTRY], schema=2))


def test_rejects_empty_entries(tmp_path: Path) -> None:
    with pytest.raises(AnswerKeyError, match="non-empty list"):
        load_answer_key(write_key(tmp_path, []))


def test_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "answer_key.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(AnswerKeyError, match="invalid JSON"):
        load_answer_key(path)


def test_defined_functions_does_not_execute_code(tmp_path: Path) -> None:
    source = tmp_path / "danger.py"
    source.write_text("raise SystemExit('executed!')\n\ndef f():\n    pass\n", encoding="utf-8")
    assert defined_functions(source) == {"f"}


def test_check_files_reports_missing_function_and_reference(tmp_path: Path) -> None:
    (tmp_path / "functions").mkdir()
    (tmp_path / "functions" / "m.py").write_text("def other():\n    pass\n", encoding="utf-8")
    bug = {
        **GOOD_ENTRY,
        "id": "X2",
        "function": "other",
        "category": "logic_bug",
        "bug_type": "x",
        "counterexample": {"args": [], "expected": 0},
    }
    entries = load_answer_key(write_key(tmp_path, [GOOD_ENTRY, bug]))
    problems = check_files(entries, tmp_path)
    assert any("f not defined" in p for p in problems)
    assert any("missing reference file" in p for p in problems)


def test_check_files_reports_missing_module_file(tmp_path: Path) -> None:
    (tmp_path / "functions").mkdir()
    entries = load_answer_key(write_key(tmp_path, [GOOD_ENTRY]))
    assert check_files(entries, tmp_path) == [f"X1: missing file {tmp_path / 'functions' / 'm.py'}"]


def test_check_files_reports_function_missing_from_reference(tmp_path: Path) -> None:
    for folder in ("functions", "reference"):
        (tmp_path / folder).mkdir()
    (tmp_path / "functions" / "m.py").write_text("def f():\n    pass\n", encoding="utf-8")
    (tmp_path / "reference" / "m.py").write_text("def g():\n    pass\n", encoding="utf-8")
    bug = {
        **GOOD_ENTRY,
        "category": "logic_bug",
        "bug_type": "x",
        "counterexample": {"args": [], "expected": 0},
    }
    entries = load_answer_key(write_key(tmp_path, [bug]))
    assert check_files(entries, tmp_path) == ["X1: f not in reference m.py"]
