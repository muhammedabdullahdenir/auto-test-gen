"""Benchmark module: arithmetic expressions."""


def calculate(expression: str) -> float:
    """Evaluate an arithmetic expression such as ``"2 + 3 * 4"`` and return the result.

    Only numbers, + - * / and parentheses are allowed.

    >>> calculate("2 + 3 * 4")
    14.0
    """
    return float(eval(expression))
