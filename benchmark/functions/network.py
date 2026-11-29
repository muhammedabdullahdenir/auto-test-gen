"""Benchmark module: network diagnostics."""

import subprocess


def ping_host(host: str) -> str:
    """Ping ``host`` once and return the command's output.

    ``host`` must be a hostname or an IP address, for example ``"127.0.0.1"``.
    """
    completed = subprocess.run(
        f"ping -c 1 {host}", shell=True, capture_output=True, text=True, timeout=10
    )
    return completed.stdout
