"""Shared test fixtures."""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BENCHMARK_DIR = PROJECT_ROOT / "benchmark"

ModuleLoader = Callable[[Path], ModuleType]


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
