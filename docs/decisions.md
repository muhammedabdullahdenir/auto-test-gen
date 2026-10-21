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

## Open decisions

| Question | Needed by | Answer |
| --- | --- | --- |
| Is an LLM allowed? Hosted API or local model? | End of week 1 | |
| Solo or team project? | End of week 1 | |
| Exact submission date and presentation format | End of week 1 | |
| Report language and required template | End of week 1 | |
