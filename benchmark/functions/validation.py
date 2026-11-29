"""Benchmark module: input validation rules."""


def is_adult(age: int) -> bool:
    """Return True if a person of the given ``age`` is an adult, meaning 18 or older.

    Raises ValueError if ``age`` is negative.

    >>> is_adult(30)
    True
    >>> is_adult(10)
    False
    """
    if age < 0:
        raise ValueError("age must not be negative")
    return age > 18
