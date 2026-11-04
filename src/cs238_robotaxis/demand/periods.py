"""The five periods of the day and the simulation clock.

The simulated day runs 3:00 a.m. to 3:00 a.m. (research/evaluation/metrics.md),
so simulation time 0 s is 3:00 a.m. Periods are the SF model's
(research/scenario-and-data/demand-fit.md): midday 9:00-15:30, PM peak
15:30-18:30 and evening 18:30-3:00 from the SFCTA; early morning 3:00-6:00
and AM peak 6:00-9:00 inferred from the remaining hours.
"""

from __future__ import annotations

DAY_START_HOUR = 3.0
DAY_S = 24 * 3600.0

PERIOD_NAMES = ("early_morning", "am_peak", "midday", "pm_peak", "evening")
# (start, end) in clock hours; the evening runs past midnight to 27 = 3 a.m.
PERIOD_HOURS = ((3.0, 6.0), (6.0, 9.0), (9.0, 15.5), (15.5, 18.5), (18.5, 27.0))


def clock_hours(sim_time_s: float) -> float:
    """Clock hour in [3, 27) for a simulation time (0 s = 3:00 a.m.)."""
    return DAY_START_HOUR + (sim_time_s % DAY_S) / 3600.0


def period_midpoints() -> list[float]:
    """Each period's middle, in clock hours: the anchors of interpolation."""
    return [(a + b) / 2 for a, b in PERIOD_HOURS]


def period_blend(sim_time_s: float) -> tuple[int, int, float]:
    """Interpolation between neighbouring periods at a time.

    Returns (period A, period B, alpha): demand at this time is
    (1 - alpha) * A + alpha * B, with alpha rising linearly from 0 at A's
    midpoint to 1 at B's (research/scenario-and-data/demand-fit.md, the
    agent's interpolation proposal). Between the evening's midpoint and the
    early morning's, the blend wraps past 3:00 a.m.
    """
    hour = clock_hours(sim_time_s)
    mids = period_midpoints()
    n = len(mids)
    # Unwrapped anchors: ..., evening (22.75), early morning of the next day (28.5).
    anchors = [*mids, mids[0] + 24.0]
    if hour < mids[0]:
        hour += 24.0
    for i in range(n):
        if anchors[i] <= hour < anchors[i + 1]:
            alpha = (hour - anchors[i]) / (anchors[i + 1] - anchors[i])
            return i, (i + 1) % n, alpha
    return n - 1, 0, 1.0
