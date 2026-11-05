"""experiments/process.py: SIGTERM must run cleanup code."""

from __future__ import annotations

import subprocess
import sys

SCRIPT = """
import os, signal, time
from cs238_robotaxis.experiments import process
process.configure(threads=1)
try:
    os.kill(os.getpid(), signal.SIGTERM)
    time.sleep(5)
finally:
    print("cleaned up", flush=True)
"""


def test_sigterm_runs_finally_blocks() -> None:
    """Without the handler the process dies at once and never prints."""
    done = subprocess.run(
        [sys.executable, "-c", SCRIPT], capture_output=True, text=True, timeout=60
    )
    assert "cleaned up" in done.stdout
    assert done.returncode == 128 + 15
