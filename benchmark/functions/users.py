"""Benchmark module: user lookup in SQLite."""

import sqlite3


def find_user(conn: sqlite3.Connection, username: str) -> list[tuple[int, str]]:
    """Return (id, name) rows from the ``users`` table whose name equals ``username``."""
    query = f"SELECT id, name FROM users WHERE name = '{username}'"
    return list(conn.execute(query).fetchall())


def delete_user(conn: sqlite3.Connection, user_id: str) -> int:
    """Delete the user whose numeric id is ``user_id`` and return the rows deleted (0 or 1)."""
    cursor = conn.execute(f"DELETE FROM users WHERE id = {user_id}")
    conn.commit()
    return cursor.rowcount
