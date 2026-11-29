"""Reference (bug-free) versions of benchmark/functions/list_utils.py. Hidden from the tool."""


def chunk_list(items: list[int], size: int) -> list[list[int]]:
    if size < 1:
        raise ValueError("size must be at least 1")
    return [items[i : i + size] for i in range(0, len(items), size)]
