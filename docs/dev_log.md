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
- Benchmark batch 2 (BM014–BM020): 2 correct (`is_leap_year`, `word_count`),
  3 logic bugs (`average` missing empty-list case, `is_adult` wrong operator,
  `truncate` violated length limit), 2 vulnerabilities (`save_upload` path traversal
  on write, `delete_user` SQL injection). Benchmark is now 20 functions.
- Counterexample check now also accepts a crash as a contradiction of the spec
  (the reference must still return the expected value, which proves the arguments are valid).
- Cross-checked correct functions against independent oracles (`calendar.isleap`,
  `collections.Counter`, `statistics.median`).
- Scope note: unsafe deserialization (`pickle`) and mutable default arguments were
  left out. `pickle` is outside the plan's four exploit classes; a mutable default
  bug needs two calls, which the single-call counterexample format cannot express.

- Pynguin 0.48.0 trial on 4 safe modules: installs and runs (separate env; it pins
  pytest<9). It reported none of the 5 planted logic bugs there and asserted buggy
  outputs as expected values. Details: `docs/baseline/pynguin_trial.md`.
- README: clone step and Windows setup pitfalls. Ruff now also skips excluded paths
  passed explicitly by pre-commit (`force-exclude`).

- Literature review: 9 sources (EvoSuite, Pynguin x2, QuickCheck, Hypothesis, oracle
  survey, mutation survey, CodaMosa, TestPilot), each citation checked against the
  publisher page or a library record. Written in Turkish (report language still open).
  See `docs/literature_review.md`. Open item: CodaMosa DOI and pages.

**Next**
- Phase 1 exit check, then Phase 2: analyzer and `atg run`.
- Optional: benchmark batch 3 (up to 30 functions).

**Blocked**
- GitHub Actions jobs do not start (account billing lock, seen 2026-10-22); checks run locally until resolved.

## 2026-11-30 (Phase 2 starts)

**Done**
- Phase 1 exit criteria met: tests green, 20 benchmark functions, Pynguin trial, 9-source literature review.
- Analyzer (`src/atg/analyzer.py`): extracts every top-level function's parameters (all five kinds,
  defaults), type hints, docstring and `>>>` examples, including multi-line examples and expected
  exceptions, without importing or running the target (D11).
- `atg analyze PATH [--json]` shows the extracted information.
- 20 new tests (89 total), 100% coverage. Two deliberately injected analyzer bugs were caught by
  the tests (10 and 2 failures).

- Spec generator (`src/atg/generators/spec.py`) and `atg generate`: every docstring example becomes
  one readable pytest test (value, `is True/False/None`, repr, expected exception). Unsupported
  examples (doctest directives, printed output) are reported with a reason (D12, D13).
  The analyzer now also records doctest directives.
- Verified by running the generated tests: on the benchmark all 30 examples become 30 passing
  tests, 0 skipped; on a purpose-built module with broken behaviour 8 of 9 tests fail (the 9th
  checks a promise the broken code still keeps). Found and fixed a design flaw while writing the
  tests: calls with side effects (`reset(data)`) must be repeated as setup.
- 113 tests, 100% coverage; two injected generator bugs were caught.

- Robustness generator (`src/atg/generators/robustness.py`): one Hypothesis test per function
  whose parameters have supported type hints (scalars, containers, unions, Optional). Checks:
  no undocumented exception, declared return type. `atg generate` now writes both kinds (D14).
- Result on the 7 safe benchmark modules: exactly 2 failures, BM003 `percent_change`
  (minimal input `old=1.0, new=0.0`) and BM016 `average` (`values=[]`). With the reference fixes
  applied: 14/14 pass, so no false alarms. 2 functions skipped (need a database connection).
- Tests caught a real generator bug: union return types produced `(int, type(None)`, which would
  have been a syntax error in generated files. Fixed, and guarded by a valid-Python test.
- Own test suite now runs generated tests only on safe modules (D15).
- 169 tests, 100% coverage; two injected generator bugs were caught.

- Interim review preparation: Turkish README with 6 figures and 3 Mermaid diagrams; English README
  moved to `README.en.md`; `docs/README.md` index. Figures are generated from real project data by
  `scripts/make_figures.py` (new optional extra `docs`). Mermaid diagrams were render-checked.

**Next**
- Phase 2, step 4: sandboxed runner (subprocess, timeout, temporary folder) and result collection.

**Blocked**
- GitHub Actions still blocked by the account billing lock.
