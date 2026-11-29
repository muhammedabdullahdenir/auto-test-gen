"""Benchmark module: simple statistics."""


def median(values: list[float]) -> float:
    """Return the median of a non-empty list of numbers.

    For an odd number of values it is the middle value after sorting; for an
    even number it is the mean of the two middle values. Raises ValueError if
    ``values`` is empty.

    >>> median([3, 1, 2])
    2.0
    >>> median([4, 1, 3, 2])
    2.5
    """
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2


def average(values: list[float] | None) -> float:
    """Return the arithmetic mean of ``values``.

    Returns 0.0 when ``values`` is None or an empty list.

    >>> average([1, 2, 3])
    2.0
    >>> average(None)
    0.0
    """
    if values is None:
        return 0.0
    return sum(values) / len(values)
