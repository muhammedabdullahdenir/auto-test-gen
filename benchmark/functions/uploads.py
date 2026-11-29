"""Benchmark module: saving uploaded files."""

import os


def save_upload(upload_dir: str, filename: str, data: bytes) -> str:
    """Save ``data`` as ``filename`` inside ``upload_dir`` and return the path written.

    Files must never be written outside ``upload_dir``.
    """
    path = os.path.join(upload_dir, filename)
    with open(path, "wb") as handle:
        handle.write(data)
    return path
