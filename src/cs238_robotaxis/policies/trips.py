"""The trip ledger: one row per human trip, the input of every metric.

Columns follow research/evaluation/metrics.md, proposal 1 (accepted):
request time, origin and destination (junction, district), how it was made,
pickup wait, arrival time, and whether a tunnel was used. Times are seconds
of simulation time; -1 means "did not happen".
"""

from __future__ import annotations

from enum import IntEnum

import numpy as np
import pandas as pd


class TripMode(IntEnum):
    """How a trip was (or is being) made."""

    WAITING = 0  # requested a robotaxi, not yet picked up or driving
    ROBOTAXI = 1
    CAR = 2  # own car, after denying or cancelling a robotaxi, or none came
    NO_TRAVEL = 3  # origin and destination junction are the same


COLUMNS: dict[str, float | int] = {
    # name: default ("_s" columns are float seconds, the rest integers)
    "request_s": -1.0,
    "origin_junction": -1,
    "destination_junction": -1,
    "origin_district": -1,
    "destination_district": -1,
    "period": -1,
    "mode": int(TripMode.WAITING),
    "assigned_s": -1.0,
    "quoted_eta_s": -1.0,
    "robotaxi": -1,
    "pickup_s": -1.0,
    "car_start_s": -1.0,
    "arrival_s": -1.0,
    "denied": 0,  # quoted ETA above the human's patience: drove instead
    "cancelled": 0,  # robotaxi's ETA rose above the patience: drove instead
    "no_robotaxi_free": 0,  # no robotaxi free at the request: drove at once
    "used_tunnel": 0,
}


class TripLedger:
    """Preallocated columns that double in size when full."""

    def __init__(self, capacity: int = 1 << 16) -> None:
        """Start empty."""
        self.size = 0
        self._arrays = {
            name: np.full(
                capacity, default, dtype=np.float64 if name.endswith("_s") else np.int64
            )
            for name, default in COLUMNS.items()
        }

    def __len__(self) -> int:
        """Number of trips."""
        return self.size

    def add(self, rows: dict[str, np.ndarray]) -> np.ndarray:
        """Append trips (columns not given take their defaults); return their ids."""
        n = len(rows["request_s"])
        while self.size + n > len(self._arrays["request_s"]):
            for name, array in self._arrays.items():
                grown = np.full(2 * len(array), COLUMNS[name], dtype=array.dtype)
                grown[: len(array)] = array
                self._arrays[name] = grown
        ids = np.arange(self.size, self.size + n)
        for name, values in rows.items():
            self._arrays[name][ids] = values
        self.size += n
        return ids

    def column(self, name: str) -> np.ndarray:
        """A column for all trips so far (a view: write through `set`)."""
        return self._arrays[name][: self.size]

    def set(self, name: str, ids: np.ndarray, values: np.ndarray | float | int) -> None:
        """Write values for some trips."""
        self._arrays[name][ids] = values

    def frame(self) -> pd.DataFrame:
        """All trips as a DataFrame."""
        return pd.DataFrame({name: self.column(name) for name in COLUMNS})
