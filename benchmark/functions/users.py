"""Benchmark module: user lookup in SQLite."""

import sqlite3


def find_user(conn: sqlite3.Connection, username: str) -> list[tuple[int, str]]:
    """Return (id, name) rows from the ``users`` table whose name equals ``username``."""
    query = f"SELECT id, name FROM users WHERE name = '{username}'"
    return list(conn.execute(query).fetchall())
