"""Benchmark module: searching."""


def binary_search(items: list[int], target: int) -> int:
    """Return the index of ``target`` in the sorted list ``items``, or -1.

    ``items`` must be sorted in ascending order.

    >>> binary_search([1, 3, 5], 3)
    1
    >>> binary_search([1, 3, 5], 4)
    -1
    """
    lo, hi = 0, len(items) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
