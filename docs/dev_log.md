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
- Benchmark batch 1 (BM008–BM013): 2 correct (`median`, `normalize_whitespace`),
  2 logic bugs (`chunk_list` boundary, `safe_divide` ignored parameter),
  2 vulnerabilities (`ping_host` command injection, `repeat_text` resource exhaustion).
  Benchmark is now 13 functions. Exploit proofs were also checked to fail on fixed versions.

**Next**
- Phase 1: benchmark batches 2–3 (target 20–30 functions).
- Pynguin trial run; literature review.

**Blocked**
- GitHub Actions jobs do not start (account billing lock, seen 2026-10-22); checks run locally until resolved.
