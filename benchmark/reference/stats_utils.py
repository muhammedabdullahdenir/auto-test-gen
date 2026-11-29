"""Reference (bug-free) versions of benchmark/functions/stats_utils.py. Hidden from the tool."""


def average(values: list[float] | None) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)
