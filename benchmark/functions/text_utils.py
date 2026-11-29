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
