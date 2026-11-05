"""Write-once result folders that two processes can fill at the same time.

A result is written into a scratch folder and renamed into place when
complete, with `record.json` written last. The scratch folder carries the
process id: with one shared name, a second process computing the same
result deletes the first one's half-written files (seen 2026-11-05, when a
diagnostic run and a one-off script both refitted the demand model). If
another process finished first, its result is kept and this one discarded.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def scratch_dir(directory: Path) -> Path:
    """An empty folder, private to this process, next to `directory`."""
    scratch = directory.with_name(f"{directory.name}.partial-{os.getpid()}")
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    return scratch


def publish(scratch: Path, directory: Path) -> Path:
    """Move the finished `scratch` folder to `directory`; return `directory`.

    If `directory` already holds a finished result (its `record.json`
    exists), another process got there first: keep it, delete `scratch`.
    """
    if (directory / "record.json").exists():
        shutil.rmtree(scratch, ignore_errors=True)
        return directory
    shutil.rmtree(directory, ignore_errors=True)  # an unfinished leftover
    scratch.rename(directory)
    return directory
