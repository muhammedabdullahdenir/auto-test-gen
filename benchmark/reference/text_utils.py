"""Reference (bug-free) versions of benchmark/functions/text_utils.py. Hidden from the tool."""


def truncate(text: str, max_len: int) -> str:
    if max_len < 3:
        raise ValueError("max_len must be at least 3")
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
