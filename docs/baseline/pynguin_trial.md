# Baseline trial: Pynguin

Date: 2026-11-30. Purpose: confirm that the Sprint 4 baseline installs and runs, and
see what kind of tests it produces on our benchmark before relying on it.

## Setup

| Item | Value |
| --- | --- |
| Tool | Pynguin 0.48.0 |
| Python | 3.11, in a **separate** virtual environment |
| Search budget | 20 s per module, `--seed 42` |
| Modules | `search`, `list_utils`, `validation`, `math_utils` (copies) |

Pynguin pins `pytest<9`, while this project uses pytest 9. This confirms decision D8:
Pynguin must live in its own environment.

Pynguin executes the code under test, so it refuses to start unless
`PYNGUIN_DANGER_AWARE` is set. It was run only on copies of benchmark modules that
cannot touch the file system, shell or network. The vulnerable modules (`users`,
`notes`, `uploads`, `network`, `calculator`) and `text_utils` (contains
`repeat_text`, which can exhaust memory) were deliberately left out.

Command, run inside a folder containing the module copies:

```bash
PYNGUIN_DANGER_AWARE=1 pynguin --project-path . --module-name search \
  --output-path ../out --maximum-search-time 20 --seed 42
```

The generated files are kept verbatim in [`pynguin_trial/`](pynguin_trial/).

## Result

Pynguin generated 13 tests (4 marked `xfail`) for the 4 modules.

| Run against | Result |
| --- | --- |
| Buggy benchmark code | 9 passed, 4 xfailed |
| Same modules with the reference fixes applied | 3 failed, 6 passed, 4 xfailed |

Per planted bug:

| Bug | Reported by Pynguin? | What happened |
| --- | --- | --- |
| BM003 `percent_change` (wrong operand) | No | Tests **assert the buggy outputs** (for example `190.02` for `old=-2075.33, new=2305.35`). They pass on the buggy code and fail on the fixed code. |
| BM004 `binary_search` (off by one) | No | No generated input searched for the last element of a sorted list. |
| BM009 `chunk_list` (drops last chunk) | No | `test_0` calls it with 5 items and size 2, which triggers the bug, but has **no assertion**. |
| BM010 `safe_divide` (ignores `default`) | No | The `default` argument was never passed. |
| BM017 `is_adult` (`>` instead of `>=`) | No | Age 18 was never tried. |

## What this means for the project

Pynguin is a **regression** test generator: its oracle is "whatever the code does
now". It reaches code paths well, but it cannot tell a bug from intended behavior,
because it never reads the specification. Of the 5 planted logic bugs in these
modules, it reported none, and for one of them it wrote tests that would make a
correct fix look like a regression.

This is exactly the gap `atg` targets: checking actual behavior against the
*documented* behavior (docstring examples, stated properties such as "never longer
than `max_len`", and boundaries named in the docstring such as "18 or older").

Limitations of this trial: one seed, a 20-second budget and 4 modules. The Sprint 4
evaluation will use the full benchmark, longer budgets and several seeds.
