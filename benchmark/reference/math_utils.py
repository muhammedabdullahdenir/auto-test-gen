"""Reference (bug-free) versions of benchmark/functions/math_utils.py. Hidden from the tool."""


def percent_change(old: float, new: float) -> float:
    if old == 0:
        raise ValueError("old must not be zero")
    return (new - old) / old * 100
