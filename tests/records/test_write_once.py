"""records/write_once.py: concurrent writers do not destroy each other's work."""

from __future__ import annotations

from pathlib import Path

from cs238_robotaxis.records.write_once import publish, scratch_dir


def test_scratch_folders_are_private_and_first_finished_result_is_kept(
    tmp_path: Path,
) -> None:
    target = tmp_path / "result"
    first = scratch_dir(target)
    (first / "record.json").write_text("first")
    # A second writer (another process id) gets its own folder.
    second = first.with_name(f"{target.name}.partial-other")
    second.mkdir()
    (second / "record.json").write_text("second")
    assert first != second
    assert (first / "record.json").exists()

    publish(first, target)
    publish(second, target)  # finished later: discarded, the first kept
    assert (target / "record.json").read_text() == "first"
    assert not first.exists()
    assert not second.exists()


def test_an_unfinished_leftover_is_replaced(tmp_path: Path) -> None:
    target = tmp_path / "result"
    target.mkdir()
    (target / "half.bin").write_text("x")  # no record.json: unfinished
    scratch = scratch_dir(target)
    (scratch / "record.json").write_text("done")
    publish(scratch, target)
    assert sorted(p.name for p in target.iterdir()) == ["record.json"]
