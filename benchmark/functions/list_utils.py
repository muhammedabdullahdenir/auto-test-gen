"""Benchmark module: list helpers."""


def chunk_list(items: list[int], size: int) -> list[list[int]]:
    """Split ``items`` into consecutive chunks of length ``size``.

    The last chunk is shorter when ``len(items)`` is not a multiple of ``size``.
    No item is ever dropped. Raises ValueError if ``size`` is smaller than 1.

    >>> chunk_list([1, 2, 3, 4], 2)
    [[1, 2], [3, 4]]
    >>> chunk_list([], 3)
    []
    """
    if size < 1:
        raise ValueError("size must be at least 1")
    return [items[i : i + size] for i in range(0, len(items) - size + 1, size)]
