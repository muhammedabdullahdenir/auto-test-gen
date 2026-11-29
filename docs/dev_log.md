# Development log

One short entry per working day: done, next, blocked.

## 2026-10-21 (Sprint 1, day 0)

**Done**
- Project skeleton: packaging, CLI (`atg --version`, `atg doctor`), VS Code config,
  ruff, mypy, pre-commit, GitHub Actions CI.
- Benchmark seed: 7 functions (2 correct, 2 logic bugs, 3 vulnerabilities) with an
  answer key, reference fixes, and tests that prove every claim in the key.

**Next**
- Set up the environment locally; `atg doctor` must pass.
- Create the GitHub repository and push; confirm CI is green.
- Answer the open decisions in `docs/decisions.md`.
- Grow the benchmark toward 20–30 functions.
- Start the literature review.

**Blocked**
- Nothing.

## 2026-11-29 (resume)

**Done**
- Resumed after a pause (development machine was reset; code was safe on GitHub at `8bdb3b6`).
- Re-verified the repository from a clean clone on Python 3.11: `atg doctor` passes, 48 tests pass, ruff, mypy and bandit clean.
- Recorded answers to open decisions: solo project, LLM allowed, submission date unknown (D9, D10).

**Next**
- Phase 1: grow the benchmark from 7 to 20–30 functions in proven batches.
- Pynguin trial run; literature review.

**Blocked**
- GitHub Actions jobs do not start (account billing lock, seen 2026-10-22); checks run locally until resolved.
