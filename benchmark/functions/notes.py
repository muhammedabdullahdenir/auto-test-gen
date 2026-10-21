"""Benchmark module: reading note files."""

import os


def read_note(base_dir: str, name: str) -> str:
    """Return the text of the note file ``name`` stored inside ``base_dir``.

    Only files inside ``base_dir`` may be read.
    """
    with open(os.path.join(base_dir, name), encoding="utf-8") as handle:
        return handle.read()
