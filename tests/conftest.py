"""Shared test fixtures."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BENCHMARK_DIR = PROJECT_ROOT / "benchmark"

# Benchmark modules whose functions touch no file system, shell, network or eval.
# Only these may be run with generated (random) inputs inside the test suite.
SAFE_MODULES = (
    "date_utils",
    "list_utils",
    "math_utils",
    "search",
    "stats_utils",
    "text_utils",
    "validation",
)

ModuleLoader = Callable[[Path], ModuleType]


def run_pytest(folder: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run pytest on ``folder`` in a fresh process with no project configuration."""
    (folder / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args, str(folder)],
        cwd=folder,
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


def _load(path: Path) -> ModuleType:
    """Import a Python file under a unique name, without touching sys.path."""
    name = f"_bench_{path.parent.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def load_module() -> ModuleLoader:
    return _load


@pytest.fixture
def benchmark_dir() -> Path:
    return BENCHMARK_DIR
