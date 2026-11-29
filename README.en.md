# auto-test-gen (`atg`)

> **Türkçe açıklama:** [README.md](README.md)

Automated test case generation for Python functions. Given a function and its
specification (docstring, type hints), `atg` generates pytest tests, runs them in a
sandbox and reports:

- **spec mismatches**: the code does something different from what it is documented to do
- **robustness failures**: crashes, unhandled exceptions or hangs on unusual input
- **security findings**: injection, unsafe `eval`, path traversal, resource exhaustion

> Status: **Phase 2 (first working version) in progress.** The CLI has `--version`,
> `doctor`, `analyze` and `generate`. The `run` command arrives once the runner exists.

## Requirements

- Python **3.11 or newer** (3.11–3.13 are tested in CI)
- Git
- VS Code (recommended; settings and extensions are included)

## Setup

**Get the code.** Clone the repository into a plain local folder such as
`C:\dev` (Windows). Keep it **out of OneDrive, Dropbox or other synced folders**:
syncing thousands of virtual-environment files locks them and breaks installs.

```powershell
mkdir C:\dev -Force
cd C:\dev
git clone https://github.com/muhammedabdullahdenir/auto-test-gen.git
cd auto-test-gen
```

Run the commands below from this project folder (the one containing `pyproject.toml`).

**Windows (PowerShell)**

Use **PowerShell**, not Command Prompt: the prompt must start with `PS`.
Check your installed Python versions with `py -0` and use one that is 3.11 or newer.

```powershell
py -3.13 -m venv .venv            # or py -3.11 / py -3.12
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pre-commit install
atg doctor
```

If PowerShell refuses to run `Activate.ps1`, run this once and try again:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,mutation]"
pre-commit install
atg doctor
```

`atg doctor` must end with **All required checks passed.**

Then open the **project folder itself** in VS Code (File → Open Folder… →
`auto-test-gen`, not its parent), accept the recommended extensions, and pick the
`.venv` interpreter if VS Code asks (Ctrl+Shift+P → *Python: Select Interpreter*).

Troubleshooting:

- **`atg` or `pytest` is not recognized**: the virtual environment is not active.
  Run `.\.venv\Scripts\Activate.ps1`; the prompt must start with `(.venv)`.
  Every new terminal needs this (VS Code's terminal does it automatically).
- **Never move or rename the project folder after creating `.venv`**: the environment
  stores its own path and stops working. If you must move it, delete `.venv` and
  repeat the setup.

## Everyday commands

| Task | Command |
| --- | --- |
| All tests | `pytest` |
| Fast tests only (skip bandit runs) | `pytest -m "not slow"` |
| Tests with coverage | `pytest --cov` |
| Lint and auto-fix | `ruff check --fix .` |
| Format | `ruff format .` |
| Type check | `mypy` |
| Security scan of the tool | `bandit -c pyproject.toml -r src` |
| Show what the analyzer extracts | `atg analyze benchmark/functions` (add `--json` for JSON) |
| Write spec and robustness tests | `atg generate benchmark/functions --out out/generated` |
| Regenerate the figures in `docs/images` | `pip install -e ".[docs]"` then `python scripts/make_figures.py` |

Before every commit, pre-commit runs ruff and mypy automatically; before every push
it also runs the fast tests.

## Project layout

```
src/atg/            the tool (CLI, doctor, benchmark loader, analyzer, generators/)
tests/              tests for the tool itself, plus benchmark ground-truth checks
benchmark/
  functions/        target functions: correct, buggy and vulnerable (on purpose)
  reference/        bug-free versions of the buggy functions (hidden from the tool)
  answer_key.json   ground truth for evaluation (hidden from the tool)
docs/               decisions, dev log, literature review, Pynguin trial, figures
scripts/            make_figures.py (figures from real project data)
```

## The benchmark

`benchmark/functions/` contains **deliberately buggy and insecure code**. Never copy
it into real projects. Ruff and bandit skip these folders on purpose.

Every function is listed in `benchmark/answer_key.json` as `correct`, `logic_bug` or
`vulnerability`. `tests/test_benchmark_ground_truth.py` proves every claim in the key:

| Category | What must be true |
| --- | --- |
| `correct` | Has at least one docstring example, and all examples pass |
| `logic_bug` | Docstring examples still pass; the reference returns `expected` on the counterexample; the buggy function returns something else or raises an exception |
| `vulnerability` | An exploit proof in `EXPLOITS` succeeds; bandit reports each listed `bandit_ids` |

### Adding a benchmark function

1. Put the function in `benchmark/functions/<module>.py` with a clear docstring.
2. Add an entry to `benchmark/answer_key.json` with the next free id (`BM008`, …).
3. For a `logic_bug`: add the fixed version to `benchmark/reference/<module>.py` and
   a `counterexample`.
4. For a `vulnerability`: add an `exploit_...` function and register it in `EXPLOITS`
   in `tests/test_benchmark_ground_truth.py`. Use harmless payloads only.
5. Run `pytest`. It fails until every claim is proven.

## Mutation testing (from Sprint 3)

mutmut 3 needs `os.fork`, which Windows lacks. On Windows, run it inside WSL
(Ubuntu): clone the repo there and install with `pip install -e ".[dev,mutation]"`.

## Baseline: Pynguin

Pynguin is used as a comparison baseline in Sprint 4. Install it in a **separate**
virtual environment so its pinned dependencies cannot clash with ours. Pynguin runs
the code it tests, so it refuses to start unless the environment variable
`PYNGUIN_DANGER_AWARE` is set; only run it on the benchmark.
