"""Reference (bug-free) versions of benchmark/functions/validation.py. Hidden from the tool."""


def is_adult(age: int) -> bool:
    if age < 0:
        raise ValueError("age must not be negative")
    return age >= 18
