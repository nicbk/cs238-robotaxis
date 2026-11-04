"""District-to-district car trips, and iterative proportional fitting.

Decided (research/scenario-and-data/demand-fit.md, decisions 1 and 6): intra-SF
car trips (drive plus Uber/Lyft) from the SF model's 2015 trip patterns, and
each period's matrix from the daily one fitted to that period's origin and
destination district shares.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from jaxtyping import Float

from cs238_robotaxis.demand.zones import DISTRICTS, column_key


def car_trip_matrix(trip_patterns_json: Path) -> Float[np.ndarray, "12 12"]:
    """Daily car person trips from district (row) to district (column), 2015."""
    rows = json.loads(trip_patterns_json.read_text())
    index = {name: i for i, name in enumerate(DISTRICTS)}
    matrix = np.zeros((len(DISTRICTS), len(DISTRICTS)))
    for row in rows:
        if row["year"] != "2015" or row["group_purpose"] != "total":
            continue
        if (
            row["group_mode"] not in ("drive", "uber/lyft")
            or row["odistrict"] not in index
        ):
            continue
        o = index[row["odistrict"]]
        for d, name in enumerate(DISTRICTS):
            matrix[o, d] += float(row[column_key(name)])
    return matrix


def iterative_proportional_fit(
    seed: Float[np.ndarray, "n n"],
    row_totals: Float[np.ndarray, " n"],
    column_totals: Float[np.ndarray, " n"],
    iterations: int = 200,
) -> Float[np.ndarray, "n n"]:
    """Scale `seed` so its rows and columns sum to the given totals.

    The totals must have the same sum. The result keeps the seed's
    odds ratios (its pattern of who goes where), changing only the margins.
    """
    matrix = seed.astype(np.float64).copy()
    for _ in range(iterations):
        matrix *= (row_totals / np.maximum(matrix.sum(axis=1), 1e-300))[:, None]
        matrix *= (column_totals / np.maximum(matrix.sum(axis=0), 1e-300))[None, :]
    return matrix
