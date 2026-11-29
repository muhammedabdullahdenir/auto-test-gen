"""Benchmark module: small numeric helpers."""


def clamp(value: int, low: int, high: int) -> int:
    """Limit ``value`` to the closed range [low, high].

    Raises ValueError if ``low`` is greater than ``high``.

    >>> clamp(5, 0, 10)
    5
    >>> clamp(-3, 0, 10)
    0
    >>> clamp(42, 0, 10)
    10
    """
    if low > high:
        raise ValueError("low must not be greater than high")
    return max(low, min(value, high))


def percent_change(old: float, new: float) -> float:
    """Return the percentage change from ``old`` to ``new``.

    The formula is (new - old) / old * 100. Raises ValueError if ``old`` is 0.

    >>> percent_change(80, 80)
    0.0
    """
    if old == 0:
        raise ValueError("old must not be zero")
    return (new - old) / new * 100


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """Return ``a / b``, or ``default`` when ``b`` is zero.

    >>> safe_divide(6, 3)
    2.0
    >>> safe_divide(1, 0)
    0.0
    """
    if b == 0:
        return 0.0
    return a / b
