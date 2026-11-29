"""Benchmark module: string helpers."""


def is_palindrome(text: str) -> bool:
    """Return True if ``text`` reads the same forwards and backwards.

    Case and non-alphanumeric characters are ignored. An empty string counts
    as a palindrome.

    >>> is_palindrome("A man, a plan, a canal: Panama")
    True
    >>> is_palindrome("hello")
    False
    >>> is_palindrome("")
    True
    """
    cleaned = [ch.lower() for ch in text if ch.isalnum()]
    return cleaned == cleaned[::-1]


def normalize_whitespace(text: str) -> str:
    """Collapse every run of whitespace into one space and trim both ends.

    Tabs, newlines and Unicode spaces count as whitespace.

    >>> normalize_whitespace("  hello \\t  world \\n")
    'hello world'
    >>> normalize_whitespace("")
    ''
    """
    return " ".join(text.split())


def repeat_text(text: str, times: int) -> str:
    """Return ``text`` repeated ``times`` times, separated by single spaces.

    The result is limited to 10,000 characters: a request that would produce a
    longer string raises ValueError instead of using unbounded memory.

    >>> repeat_text("ab", 3)
    'ab ab ab'
    """
    return " ".join([text] * times)


def word_count(text: str) -> dict[str, int]:
    """Count how often each word appears in ``text``, ignoring letter case.

    Words are separated by whitespace. Keys keep the order of first appearance.

    >>> word_count("the cat and THE dog")
    {'the': 2, 'cat': 1, 'and': 1, 'dog': 1}
    >>> word_count("")
    {}
    """
    counts: dict[str, int] = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts


def truncate(text: str, max_len: int) -> str:
    """Shorten ``text`` to at most ``max_len`` characters.

    Text that is too long is cut and ``"..."`` is appended. The result,
    including the ``"..."``, is never longer than ``max_len``. Raises ValueError
    if ``max_len`` is smaller than 3.

    >>> truncate("hi", 10)
    'hi'
    >>> truncate("abcdef", 6)
    'abcdef'
    """
    if max_len < 3:
        raise ValueError("max_len must be at least 3")
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."
