"""The rate of new trips over the day.

Decided (author, 2026-11-04; research/scenario-and-data/demand-fit.md,
decision 4): the AM peak (7:00-9:00) holds 12.1% and the PM peak (4:30-6:30)
13.4% of the day's trips, from CMP 2025 all-vehicle counts on SF streets;
the remaining hours follow the 2017 NHTS Bay Area weekday car-trip start
times. The total is 1.73M trips per day (decision 1).

Interpolation (agent's proposal, awaiting the author): the rate is
piecewise linear through the half-hour bins' values placed at their
midpoints, so it never jumps, then scaled so the day's total is exact.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import numpy as np
from jaxtyping import Float

from cs238_robotaxis.demand.periods import DAY_S, DAY_START_HOUR

BINS = 48  # half-hours, from midnight
AM_PEAK_BINS = range(14, 18)  # 7:00-9:00
PM_PEAK_BINS = range(33, 37)  # 16:30-18:30
SF_OAKLAND_CBSA = "41860"
TUESDAY_TO_THURSDAY = {"03", "04", "05"}
CAR_MODES = {"03", "04", "05", "06", "17", "18"}  # codebook v1.2, see evidence script


def nhts_half_hour_shape(nhts_zip: Path) -> Float[np.ndarray, " 48"]:
    """Weighted share of Bay Area weekday car trips starting in each half-hour.

    Same selection as research/scenario-and-data/evidence/nhts_bay_area_profile.py.
    """
    weights = np.zeros(BINS)
    with zipfile.ZipFile(nhts_zip) as archive, archive.open("trippub.csv") as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")):
            if (
                row["HH_CBSA"] != SF_OAKLAND_CBSA
                or row["TRAVDAY"] not in TUESDAY_TO_THURSDAY
                or row["TRPTRANS"] not in CAR_MODES
            ):
                continue
            hhmm = int(row["STRTTIME"])
            minute = (hhmm // 100) * 60 + hhmm % 100
            weights[(minute // 30) % BINS] += float(row["WTTRDFIN"])
    return weights / weights.sum()


def cmp_peak_shares(
    daily_csv: Path, peaks_csv: Path, year: str = "2025"
) -> tuple[float, float]:
    """(AM peak, PM peak) share of the day's traffic at the CMP mid-block counts."""

    def rows(path: Path) -> dict[str, dict[str, str]]:
        with path.open(encoding="utf-8-sig") as f:
            return {r["Year"]: r for r in csv.DictReader(f)}

    daily = float(rows(daily_csv)[year]["all locations"])
    peaks = rows(peaks_csv)[year]
    return float(peaks["All AM"]) / daily, float(peaks["All PM"]) / daily


def corrected_shape(
    nhts_shape: Float[np.ndarray, " 48"], am_share: float, pm_share: float
) -> Float[np.ndarray, " 48"]:
    """NHTS shape with the two CMP peak windows rescaled to the measured shares."""
    shape = nhts_shape.copy()
    am, pm = list(AM_PEAK_BINS), list(PM_PEAK_BINS)
    rest = [b for b in range(BINS) if b not in am and b not in pm]
    shape[am] *= am_share / shape[am].sum()
    shape[pm] *= pm_share / shape[pm].sum()
    shape[rest] *= (1.0 - am_share - pm_share) / shape[rest].sum()
    return shape


def rate_knots(
    shape: Float[np.ndarray, " 48"], trips_per_day: float
) -> tuple[Float[np.ndarray, " k"], Float[np.ndarray, " k"]]:
    """Knots (simulation time s, trips per second) of the piecewise-linear rate.

    Knots sit at half-hour midpoints, in simulation time (0 s = 3:00 a.m.),
    with the first knot repeated a day later so the rate wraps smoothly. The
    rates are scaled so the integral over one day is `trips_per_day`.
    """
    clock_mid_h = (np.arange(BINS) + 0.5) / 2.0
    sim_h = (clock_mid_h - DAY_START_HOUR) % 24.0
    order = np.argsort(sim_h)
    times = sim_h[order] * 3600.0
    rates = shape[order] * trips_per_day / 1800.0
    times = np.concatenate([[times[-1] - DAY_S], times, [times[0] + DAY_S]])
    rates = np.concatenate([[rates[-1]], rates, [rates[0]]])
    grid = np.linspace(0.0, DAY_S, 86_401)
    integral = float(np.trapezoid(np.interp(grid, times, rates), grid))
    return times, rates * (trips_per_day / integral)
