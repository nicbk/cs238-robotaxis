"""Day seeds: training and evaluation days can never coincide.

Decided (research/evaluation/days-seeds-and-statistics.md, decision 2): a day
is a demand seed derived from the run seed and a label `train/<i>` or
`eval/<j>` by hashing, so the two sets cannot overlap; the code asserts it.
"""

from __future__ import annotations

import hashlib

NAMESPACES = ("train", "eval")


def day_seed(run_seed: int, namespace: str, index: int) -> int:
    """63-bit seed of day `index` in `namespace` ("train" or "eval")."""
    if namespace not in NAMESPACES:
        raise ValueError(f"namespace must be one of {NAMESPACES}, not {namespace!r}")
    digest = hashlib.sha256(f"{run_seed}/demand/{namespace}/{index}".encode()).digest()
    return int.from_bytes(digest[:8], "big") >> 1


def assert_disjoint(train_seeds: list[int], eval_seeds: list[int]) -> None:
    """Raise if any seed is used for both training and evaluation."""
    shared = set(train_seeds) & set(eval_seeds)
    if shared:
        raise AssertionError(
            f"{len(shared)} day seeds are in both training and evaluation"
        )
