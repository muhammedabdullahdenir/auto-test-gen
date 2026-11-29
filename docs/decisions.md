# Decision record

Short record of decisions, so the final report can explain *why*, not only *what*.

| # | Date | Decision | Reason |
| --- | --- | --- | --- |
| D1 | 2026-10-21 | Target Python functions only; tool written in Python 3.11+ | Narrow scope fits 3–4 weeks; 3.11+ gives modern typing and good error messages |
| D2 | 2026-10-21 | src layout, hatchling build, single `pyproject.toml` | One config file for every tool; src layout catches packaging mistakes early |
| D3 | 2026-10-21 | Typer for the CLI | Typed, self-documenting commands with little code |
| D4 | 2026-10-21 | ruff + mypy (strict) + pre-commit, CI on Windows and Linux | Catch errors before they reach `main`; the developer machine and CI behave the same |
| D5 | 2026-10-21 | Benchmark validation reads files with `ast`, never imports them | Benchmark code is deliberately unsafe; the tool must not run it in-process |
| D6 | 2026-10-21 | Every answer-key claim is proven by a test | An unproven ground truth would make the evaluation numbers meaningless |
| D7 | 2026-10-21 | mutmut kept in an optional extra, run via WSL on Windows | mutmut 3 relies on `os.fork`, unavailable on Windows |
| D8 | 2026-10-21 | Pynguin installed in a separate environment | Avoid dependency clashes; it is only needed for the Sprint 4 comparison |
| D9 | 2026-11-29 | LLM support is optional and clearly separated | The course allows LLM use; LLM-proposed expected values are reported as lower confidence and the rule-based pipeline must work without them, so results stay reproducible |
| D10 | 2026-11-29 | Plan by phases with exit criteria instead of fixed dates | The submission date is not announced; each phase ends only when its checks pass |
| D11 | 2026-11-30 | The analyzer collects top-level functions only, and parses docstring examples with `doctest.DocTestParser` without running them | Matches the scope (single functions); the standard parser handles multi-line examples and expected exceptions exactly as doctest does, and nothing is executed (D5) |
| D12 | 2026-11-30 | Spec tests compare literal results by value, repeat earlier no-output examples as setup, and report every example they cannot translate | Value comparison gives readable `assert actual == 4` tests; setup repetition keeps doctest's shared-state behavior (`reset(data)` then `data`); skipped examples are listed with a reason so nothing is silently lost |
| D13 | 2026-11-30 | Generated test code is built with small Python functions, not Jinja2 templates | Each test is a few lines; plain code is easier to test exhaustively. Jinja2 stays available for the HTML report |
| D14 | 2026-11-30 | Robustness tests use implicit oracles only: no exception the docstring does not name, and the declared return type (outer level). Inputs are bounded (ints ±1000, floats ±1e6 without NaN/inf, 50 characters, 20 items) and Hypothesis runs derandomized | Needs no knowledge of the right answer; bounded inputs keep runs fast and memory-safe (huge inputs are the security layer's job); derandomized runs are reproducible |
| D15 | 2026-11-30 | The project's own test suite runs generated tests only on benchmark modules that touch no shell, file system, network or `eval` (`SAFE_MODULES`) | Random inputs reaching `ping_host` or `save_upload` could run commands or write files; executing unsafe targets is the sandboxed runner's job |

## Open decisions

| Question | Needed by | Answer |
| --- | --- | --- |
| Is an LLM allowed? Hosted API or local model? | End of week 1 | Allowed (answered 2026-11-29). Hosted API or local model still to choose |
| Solo or team project? | End of week 1 | Solo (answered 2026-11-29) |
| Exact submission date and presentation format | End of week 1 | Not announced yet; plan by phases, not fixed dates |
| Report language and required template | End of week 1 | |
