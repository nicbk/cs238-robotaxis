from pathlib import Path

import pytest

from cs238_robotaxis.network.sources import ChecksumMismatchError, PinnedFile, fetch
from cs238_robotaxis.records.cache_key import file_sha256


def test_cached_file_with_the_pinned_hash_is_returned(tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("hello")
    pinned = PinnedFile(
        "x.txt", "https://invalid.example/x", file_sha256(tmp_path / "x.txt"), "", ""
    )
    assert fetch(pinned, tmp_path) == tmp_path / "x.txt"


def test_changed_file_is_refused(tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("changed upstream")
    pinned = PinnedFile(
        "x.txt", "https://invalid.example/x", "0" * 64, "2026-11-04", ""
    )
    with pytest.raises(ChecksumMismatchError, match="re-pin"):
        fetch(pinned, tmp_path)
