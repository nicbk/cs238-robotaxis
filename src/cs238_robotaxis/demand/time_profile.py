"""The rate of new trips over the day.

Decided (author, 2026-11-04; research/scenario-and-data/demand-fit.md,
decision 4): the AM peak (7:00-9:00) holds 12.1% and the PM peak (4:30-6:30)
13.4% of the day's trips, from CMP 2025 all-vehicle counts on SF streets.

The shape of the rest of the day (author, 2026-11-05, decision 4 revised:
"Address each of the problem you brought up"; agent's choice of source,
awaiting review): measured weekday counts of passenger cars on urban
principal arterials, Ohio DOT 2021, 4,445 permanent and portable counters.
No hourly all-vehicle counts on SF streets are published; this is the same
kind of measurement as the CMP counts, and its own 7-9 a.m. share (12.4%) is
close to SF's. It replaced the 2017 NHTS trip start times, whose peaks are
far sharper than SF's counts (18.6% in 7-9 a.m.): rescaling only the two
peak windows of that shape made 3-4 p.m. the busiest hour of the day.

Interpolation (agent's proposal, awaiting the author): the rate is
piecewise linear through the half-hour bins' values placed at their
midpoints, so it never jumps, then scaled so the day's total is exact.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from jaxtyping import Float

from cs238_robotaxis.demand.periods import DAY_S, DAY_START_HOUR

BINS = 48  # half-hours, from midnight
AM_PEAK_BINS = range(14, 18)  # 7:00-9:00
PM_PEAK_BINS = range(33, 37)  # 16:30-18:30


# Ohio DOT, "Hourly Percent by Vehicle Type, Urban Principal Arterial",
# weekdays (Monday-Friday) 2021, passenger cars (P&A column), vehicles per
# clock hour from midnight. Source PDF (via the Franklin County Engineer):
# https://franklincountyengineer.org/wp-content/uploads/2016/04/Pages-from-HourlyPercentbyVehicleTypebyFCWeekday-ODOT-2019-2021.pdf
# (sha256 4d5292e4b66e87ae25784fce3629dd99f1d7e03fcac4a7544f321fcbadf4a10b,
# read 2026-11-05; research/sources.md).
URBAN_ARTERIAL_CARS_BY_HOUR = (
    322_657, 185_712, 170_725, 259_501, 669_469, 1_955_939,
    4_042_879, 6_079_303, 5_708_179, 5_069_365, 5_149_770, 5_690_975,
    6_124_931, 6_209_321, 6_913_138, 7_891_732, 8_336_165, 7_861_161,
    5_597_635, 3_916_106, 2_883_489, 2_008_679, 1_291_567, 788_344,
)  # fmt: skip


def count_half_hour_shape() -> Float[np.ndarray, " 48"]:
    """Share of the day's arterial car traffic in each half-hour from midnight.

    Each hour's count is split evenly between its two half-hours.
    """
    hourly = np.asarray(URBAN_ARTERIAL_CARS_BY_HOUR, dtype=np.float64)
    return np.repeat(hourly / hourly.sum() / 2.0, 2)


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
    base_shape: Float[np.ndarray, " 48"], am_share: float, pm_share: float
) -> Float[np.ndarray, " 48"]:
    """`base_shape` with the two CMP peak windows rescaled to the measured shares."""
    shape = base_shape.copy()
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
