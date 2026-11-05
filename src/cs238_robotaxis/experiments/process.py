"""Process settings shared by the long-running experiment commands."""

from __future__ import annotations

import signal
import sys
from types import FrameType

import torch


def configure(threads: int) -> None:
    """Fix PyTorch's thread count and make SIGTERM run cleanup code.

    Threads: PyTorch's default is one thread per core. On 2026-11-05, on the
    4-CPU session machine, a full day left at the default slowed about
    tenfold once a second job shared the CPUs. Stating the count makes the
    run's speed a property of the command rather than of the library default.

    SIGTERM: by default it ends Python at once, skipping `finally` blocks, so
    a stopped run left its routing worker processes running. Turning it into
    SystemExit runs the cleanup that closes them (AGENTS.md, "Every paid job
    has a hard stop": a job is not finished until nothing is still running).
    """
    torch.set_num_threads(threads)

    def stop(signum: int, frame: FrameType | None) -> None:
        sys.exit(128 + signum)

    signal.signal(signal.SIGTERM, stop)
