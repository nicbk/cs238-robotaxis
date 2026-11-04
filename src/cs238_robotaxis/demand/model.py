"""The fitted demand model: everything the sampler needs, as arrays.

Shapes: P periods (5), K mixture components, D districts (12), and a raster
grid of rows x cols cells. Units: local metres, seconds, trips per second.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

import numpy as np
from jaxtyping import Float, Int


@dataclass(frozen=True)
class DemandModel:
    """Fitted parameters. See the module docstring for shapes."""

    origin_weights: Float[np.ndarray, "P K"]
    origin_means: Float[np.ndarray, "P K 2"]
    origin_covariances: Float[np.ndarray, "P K 2 2"]
    destination_means: Float[np.ndarray, "P K 2"]
    destination_covariances: Float[np.ndarray, "P K 2 2"]
    # Destination component weights for an origin in each district.
    destination_weights: Float[np.ndarray, "P D K"]
    # Piecewise-linear trip rate: knots in simulation seconds, trips per second.
    rate_times_s: Float[np.ndarray, " T"]
    rate_per_s: Float[np.ndarray, " T"]
    raster_grid: Int[np.ndarray, "rows cols"]
    raster_origin_m: Float[np.ndarray, " 2"]
    raster_cell_m: float
    trips_per_day: float
    district_names: tuple[str, ...]
    period_names: tuple[str, ...]

    def save(self, directory: Path) -> None:
        """Write `demand.npz` (arrays) and `demand.json` (names, scalars)."""
        arrays = {
            f.name: getattr(self, f.name)
            for f in fields(self)
            if isinstance(getattr(self, f.name), np.ndarray)
        }
        other = {
            f.name: getattr(self, f.name) for f in fields(self) if f.name not in arrays
        }
        np.savez_compressed(directory / "demand.npz", **arrays)
        (directory / "demand.json").write_text(json.dumps(other, indent=1))

    @classmethod
    def load(cls, directory: Path) -> DemandModel:
        """Read a model written by `save`."""
        values: dict[str, Any] = {}
        with np.load(directory / "demand.npz") as data:
            for name in data.files:
                values[name] = data[name]
        other: dict[str, Any] = json.loads((directory / "demand.json").read_text())
        for name, value in other.items():
            values[name] = tuple(value) if isinstance(value, list) else value  # pyright: ignore[reportUnknownArgumentType]
        return cls(**values)
