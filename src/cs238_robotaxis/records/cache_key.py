"""Cache keys: SHA-256 of canonical JSON.

See research/experiment-tracking/index.md, item 2.

A result is stored under its key and never recomputed while the key is
unchanged (AGENTS.md, "Never pay twice for the same result"). The key covers
the stage's config, the code that computes it, the locked dependencies, and
the checksums of its input data. Python's built-in `hash()` is never used,
because it is salted per process.
"""

import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
"""The repository root: src/cs238_robotaxis/records/ is three levels below it."""


def canonical_json(value: Any) -> str:
    """Serialise `value` deterministically: sorted keys, no whitespace, no NaN.

    Raises:
        ValueError: if `value` contains a NaN or infinite float, which has no
            canonical JSON form.
    """
    _reject_non_finite(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _reject_non_finite(value: Any) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"non-finite float {value!r} cannot be part of a cache key")
    if isinstance(value, dict):
        for item in value.values():  # pyright: ignore[reportUnknownVariableType]
            _reject_non_finite(item)
    elif isinstance(value, list | tuple):
        for item in value:  # pyright: ignore[reportUnknownVariableType]
            _reject_non_finite(item)


def sha256_hex(text: str) -> str:
    """SHA-256 of a UTF-8 string, as 64 hex characters."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    """SHA-256 of a file's bytes, read in 16 MiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 24):
            digest.update(chunk)
    return digest.hexdigest()


def code_version() -> dict[str, Any]:
    """The version of the package code, for a cache key.

    `tree` is `git rev-parse HEAD:src/cs238_robotaxis`, so editing documents
    does not change it. `dirty` is True if the package has uncommitted
    changes; their diff is hashed into `dirty_diff_sha256` so two different
    dirty trees never share a key. Free local runs may use a dirty tree; paid
    runs may not (research/experiment-tracking/index.md, item 4).
    """
    package = "src/cs238_robotaxis"
    tree = _git("rev-parse", f"HEAD:{package}")
    diff = _git("diff", "HEAD", "--", package)
    untracked = _git("ls-files", "--others", "--exclude-standard", "--", package)
    dirty = bool(diff or untracked)
    version: dict[str, Any] = {"tree": tree, "dirty": dirty}
    if dirty:
        version["dirty_diff_sha256"] = sha256_hex(diff + "\n" + untracked)
    return version


def lock_sha256() -> str:
    """SHA-256 of uv.lock: every locked dependency version."""
    return file_sha256(REPO_ROOT / "uv.lock")


def cache_key(stage: str, config: Any, inputs: dict[str, str]) -> str:
    """The cache key of one stage's result.

    Args:
        stage: the stage's name, for example "network".
        config: the stage's resolved config, as JSON-compatible data.
        inputs: input name to SHA-256, for every data file and upstream
            result the stage reads.

    Returns:
        64 hex characters.
    """
    material = {
        "stage": stage,
        "config": config,
        "code": code_version(),
        "uv_lock": lock_sha256(),
        "inputs": inputs,
    }
    return sha256_hex(canonical_json(material))


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()
