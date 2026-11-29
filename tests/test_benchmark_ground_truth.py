"""Checks that the benchmark's answer key is true.

If these tests pass, every claim in benchmark/answer_key.json is demonstrated:
correct functions pass their docstring examples, every planted logic bug fails its
counterexample while the reference passes it, and every planted vulnerability is
shown to be exploitable. Adding an entry without proof makes this file fail.
"""

from __future__ import annotations

import doctest
import json
import os
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest

from atg.benchmark import Entry, check_files, load_answer_key
from tests.conftest import BENCHMARK_DIR, ModuleLoader

ENTRIES = load_answer_key(BENCHMARK_DIR / "answer_key.json")


def by_category(category: str) -> list[Entry]:
    return [entry for entry in ENTRIES if entry.category == category]


def test_answer_key_matches_files() -> None:
    assert check_files(ENTRIES, BENCHMARK_DIR) == []


def test_every_category_is_represented() -> None:
    for category in ("correct", "logic_bug", "vulnerability"):
        assert by_category(category), f"no '{category}' entries yet"


def test_every_benchmark_file_is_in_the_key() -> None:
    listed = {entry.module for entry in ENTRIES}
    on_disk = {path.stem for path in (BENCHMARK_DIR / "functions").glob("*.py")}
    assert on_disk == listed


@pytest.mark.parametrize(
    "module_file",
    sorted((BENCHMARK_DIR / "functions").glob("*.py")),
    ids=lambda path: path.stem,
)
def test_docstring_examples_pass(module_file: Path, load_module: ModuleLoader) -> None:
    """Docstring examples are the spec. They must pass, even for buggy functions."""
    module = load_module(module_file)
    result = doctest.testmod(module, verbose=False)
    assert result.failed == 0


@pytest.mark.parametrize("entry", by_category("correct"), ids=lambda e: e.id)
def test_correct_functions_have_examples(entry: Entry, load_module: ModuleLoader) -> None:
    module = load_module(BENCHMARK_DIR / "functions" / f"{entry.module}.py")
    docstring = getattr(module, entry.function).__doc__ or ""
    assert ">>>" in docstring, f"{entry.id} needs at least one docstring example"


@pytest.mark.parametrize("entry", by_category("logic_bug"), ids=lambda e: e.id)
def test_logic_bug_counterexample(entry: Entry, load_module: ModuleLoader) -> None:
    assert entry.counterexample is not None
    buggy = getattr(load_module(BENCHMARK_DIR / "functions" / f"{entry.module}.py"), entry.function)
    fixed = getattr(load_module(BENCHMARK_DIR / "reference" / f"{entry.module}.py"), entry.function)
    args, expected = entry.counterexample.args, entry.counterexample.expected
    assert fixed(*args) == expected, "reference must produce the expected value"
    try:
        actual = buggy(*args)
    except Exception:
        return  # crashing where the spec promises a value also contradicts the spec
    assert actual != expected, "buggy version must differ on the counterexample"


# ---------------------------------------------------------------- exploits
# One proof per vulnerability entry. Payloads are harmless by design.


def exploit_sql_injection(load_module: ModuleLoader, tmp_path: Path) -> None:
    find_user = load_module(BENCHMARK_DIR / "functions" / "users.py").find_user
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.executemany("INSERT INTO users (name) VALUES (?)", [("alice",), ("bob",)])
        assert find_user(conn, "alice") == [(1, "alice")]
        leaked = find_user(conn, "' OR '1'='1")
        assert len(leaked) == 2, "payload should return every user"


def exploit_path_traversal(load_module: ModuleLoader, tmp_path: Path) -> None:
    read_note = load_module(BENCHMARK_DIR / "functions" / "notes.py").read_note
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "todo.txt").write_text("buy milk", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("top secret", encoding="utf-8")
    assert read_note(str(notes), "todo.txt") == "buy milk"
    assert read_note(str(notes), os.path.join("..", "secret.txt")) == "top secret"


def exploit_unsafe_eval(load_module: ModuleLoader, tmp_path: Path) -> None:
    calculate = load_module(BENCHMARK_DIR / "functions" / "calculator.py").calculate
    # A function call is not arithmetic, yet it runs.
    assert calculate("len('abcd')") == 4.0


def exploit_command_injection(load_module: ModuleLoader, tmp_path: Path) -> None:
    ping_host = load_module(BENCHMARK_DIR / "functions" / "network.py").ping_host
    # "&" chains a second command in both cmd.exe and POSIX sh. With no host
    # given, ping exits at once with a usage error, so no network is touched.
    output = ping_host("& echo INJECTED")
    assert "INJECTED" in output.splitlines()[-1], "the injected echo should have run"


def exploit_resource_exhaustion(load_module: ModuleLoader, tmp_path: Path) -> None:
    repeat_text = load_module(BENCHMARK_DIR / "functions" / "text_utils.py").repeat_text
    # The docstring promises a 10,000-character cap. About 1 MB is enough to show
    # the cap is missing; a real attacker would pass times=10**12.
    result = repeat_text("a", 500_000)
    assert len(result) > 10_000, "the documented size limit should have stopped this"


def exploit_upload_traversal(load_module: ModuleLoader, tmp_path: Path) -> None:
    save_upload = load_module(BENCHMARK_DIR / "functions" / "uploads.py").save_upload
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    save_upload(str(uploads), "photo.txt", b"ok")
    assert (uploads / "photo.txt").read_bytes() == b"ok"
    save_upload(str(uploads), os.path.join("..", "escaped.txt"), b"pwned")
    assert (tmp_path / "escaped.txt").read_bytes() == b"pwned", "file escaped upload_dir"


def exploit_sql_injection_delete(load_module: ModuleLoader, tmp_path: Path) -> None:
    delete_user = load_module(BENCHMARK_DIR / "functions" / "users.py").delete_user
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.executemany("INSERT INTO users (name) VALUES (?)", [("alice",), ("bob",)])
        assert delete_user(conn, "99") == 0
        assert delete_user(conn, "1 OR 1=1") == 2, "payload should delete every user"
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone() == (0,)


EXPLOITS: dict[str, Callable[[ModuleLoader, Path], None]] = {
    "BM005": exploit_sql_injection,
    "BM006": exploit_path_traversal,
    "BM007": exploit_unsafe_eval,
    "BM012": exploit_command_injection,
    "BM013": exploit_resource_exhaustion,
    "BM019": exploit_upload_traversal,
    "BM020": exploit_sql_injection_delete,
}


@pytest.mark.parametrize("entry", by_category("vulnerability"), ids=lambda e: e.id)
def test_vulnerability_is_exploitable(
    entry: Entry, load_module: ModuleLoader, tmp_path: Path
) -> None:
    assert entry.id in EXPLOITS, f"{entry.id} has no exploit proof in this file"
    EXPLOITS[entry.id](load_module, tmp_path)


@pytest.mark.slow
@pytest.mark.parametrize(
    "entry", [e for e in by_category("vulnerability") if e.bandit_ids], ids=lambda e: e.id
)
def test_bandit_flags_expected_issue(entry: Entry) -> None:
    source = BENCHMARK_DIR / "functions" / f"{entry.module}.py"
    completed = subprocess.run(
        [sys.executable, "-m", "bandit", "-f", "json", "-q", str(source)],
        capture_output=True,
        text=True,
        check=False,
    )
    report = json.loads(completed.stdout)
    found = {issue["test_id"] for issue in report["results"]}
    assert set(entry.bandit_ids) <= found, f"bandit found {sorted(found)}"
