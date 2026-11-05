"""Demand pieces with known answers, no data needed."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from cs238_robotaxis.demand.build import DemandFitConfig, trips_per_day
from cs238_robotaxis.demand.mixtures import weights_for_target_rows
from cs238_robotaxis.demand.model import DemandModel
from cs238_robotaxis.demand.od_matrix import iterative_proportional_fit
from cs238_robotaxis.demand.periods import period_blend
from cs238_robotaxis.demand.sampler import DemandSampler
from cs238_robotaxis.demand.seeds import assert_disjoint, day_seed
from cs238_robotaxis.demand.time_profile import (
    AM_PEAK_BINS,
    PM_PEAK_BINS,
    corrected_shape,
    count_half_hour_shape,
    rate_knots,
)


def _sim_s(clock_hour: float) -> float:
    return ((clock_hour - 3.0) % 24.0) * 3600.0


def test_period_blend_is_pure_at_midpoints_and_halfway_between() -> None:
    assert period_blend(_sim_s(7.5)) == (1, 2, 0.0)  # AM peak's midpoint
    a, b, alpha = period_blend(_sim_s((7.5 + 12.25) / 2))  # AM -> midday
    assert (a, b) == (1, 2)
    assert alpha == pytest.approx(0.5)
    # 2 a.m. lies between the evening's midpoint (22.75) and the early
    # morning's (4.5, i.e. 28.5): the blend wraps past 3 a.m.
    a, b, alpha = period_blend(_sim_s(2.0))
    assert (a, b) == (4, 0)
    assert alpha == pytest.approx((26.0 - 22.75) / (28.5 - 22.75))


def test_corrected_shape_puts_the_measured_shares_in_the_peaks() -> None:
    shape = corrected_shape(np.full(48, 1 / 48), am_share=0.121, pm_share=0.134)
    assert shape[list(AM_PEAK_BINS)].sum() == pytest.approx(0.121)
    assert shape[list(PM_PEAK_BINS)].sum() == pytest.approx(0.134)
    assert shape.sum() == pytest.approx(1.0)


def test_rate_integrates_to_the_daily_total_without_jumps() -> None:
    shape = corrected_shape(
        np.linspace(1, 2, 48) / np.linspace(1, 2, 48).sum(), 0.121, 0.134
    )
    times, rates = rate_knots(shape, trips_per_day=1_730_810.0)
    grid = np.linspace(0.0, 86_400.0, 86_401)
    values = np.interp(grid, times, rates)
    assert np.trapezoid(values, grid) == pytest.approx(1_730_810.0, rel=1e-6)
    # Piecewise linear: neighbouring seconds differ by a tiny fraction.
    assert np.max(np.abs(np.diff(values))) < 0.01 * values.max()


def test_ipf_matches_margins_and_keeps_odds_ratios() -> None:
    seed = np.array([[4.0, 1.0], [1.0, 4.0]])
    fitted = iterative_proportional_fit(
        seed, np.array([0.7, 0.3]), np.array([0.5, 0.5])
    )
    np.testing.assert_allclose(fitted.sum(1), [0.7, 0.3], atol=1e-9)
    np.testing.assert_allclose(fitted.sum(0), [0.5, 0.5], atol=1e-9)
    odds = fitted[0, 0] * fitted[1, 1] / (fitted[0, 1] * fitted[1, 0])
    assert odds == pytest.approx(16.0)


def test_component_weights_recover_a_known_mixture() -> None:
    mass = np.array([[0.9, 0.1, 0.0], [0.0, 0.2, 0.8], [0.3, 0.4, 0.3]])
    true = np.array([[0.6, 0.1, 0.3], [0.1, 0.7, 0.2]])
    target = true @ mass
    weights = weights_for_target_rows(mass, np.ones(3) / 3, target)
    np.testing.assert_allclose(weights @ mass, target, atol=1e-6)


def test_day_seeds_are_namespaced_and_checked() -> None:
    train = [day_seed(0, "train", i) for i in range(1000)]
    evals = [day_seed(0, "eval", j) for j in range(1000)]
    assert_disjoint(train, evals)
    assert day_seed(0, "train", 3) == day_seed(0, "train", 3)
    with pytest.raises(AssertionError, match="both"):
        assert_disjoint(train, [train[5]])
    with pytest.raises(ValueError, match="namespace"):
        day_seed(0, "test", 0)


def _toy_model(rate_per_s: float) -> DemandModel:
    """One district: a 1 km square of land; two components per period."""
    periods, k = 5, 2
    means = np.tile(np.array([[250.0, 250.0], [750.0, 750.0]]), (periods, 1, 1))
    cov = np.tile(np.eye(2) * 200.0**2, (periods, k, 1, 1))
    return DemandModel(
        origin_weights=np.full((periods, k), 0.5),
        origin_means=means,
        origin_covariances=cov,
        destination_means=means,
        destination_covariances=cov,
        destination_weights=np.full((periods, 1, k), 0.5),
        rate_times_s=np.array([0.0, 86_400.0]),
        rate_per_s=np.array([rate_per_s, rate_per_s]),
        raster_grid=np.zeros((10, 10), dtype=np.int64),
        raster_origin_m=np.array([0.0, 0.0]),
        raster_cell_m=100.0,
        trips_per_day=rate_per_s * 86_400.0,
        district_names=("only",),
        period_names=("a", "b", "c", "d", "e"),
    )


def test_sampler_count_is_poisson_and_points_stay_on_land() -> None:
    sampler = DemandSampler(_toy_model(rate_per_s=5.0), day_seed=1)
    counts: list[int] = []
    for i in range(2_000):
        requests = sampler.step(float(i), 1.0)
        counts.append(len(requests.origin_district))
        assert bool((requests.origin_district == 0).all())
        assert bool((requests.destination_district == 0).all())
        inside = (requests.origin_xy_m >= 0) & (requests.origin_xy_m < 1_000)
        assert bool(inside.all())
    assert np.mean(counts) == pytest.approx(5.0, rel=0.05)
    assert np.var(counts) == pytest.approx(5.0, rel=0.15)  # Poisson: variance = mean


def test_same_day_seed_gives_identical_requests() -> None:
    a = DemandSampler(_toy_model(3.0), day_seed=7)
    b = DemandSampler(_toy_model(3.0), day_seed=7)
    c = DemandSampler(_toy_model(3.0), day_seed=8)
    ra = [a.step(float(t), 1.0).origin_xy_m for t in range(50)]
    rb = [b.step(float(t), 1.0).origin_xy_m for t in range(50)]
    rc = [c.step(float(t), 1.0).origin_xy_m for t in range(50)]
    assert all(torch.equal(x, y) for x, y in zip(ra, rb, strict=True))
    assert not all(
        x.shape == y.shape and torch.equal(x, y) for x, y in zip(ra, rc, strict=True)
    )


def test_count_shape_is_the_ohio_table_and_peaks_in_the_afternoon() -> None:
    shape = count_half_hour_shape()
    assert shape.sum() == pytest.approx(1.0)
    hourly = shape.reshape(24, 2).sum(axis=1)
    # Ohio DOT 2021 urban principal arterials, cars: 7-9 a.m. is 12.4%, the
    # busiest hour 4-5 p.m. at 8.8%.
    assert hourly[7] + hourly[8] == pytest.approx(0.124, abs=0.001)
    assert int(np.argmax(hourly)) == 16
    assert hourly[16] == pytest.approx(0.0876, abs=0.0005)


def test_measured_shape_keeps_the_cmp_windows_among_the_busiest_hours() -> None:
    # The defect the count shape replaced: rescaling only the windows of the
    # NHTS shape made 3-4 p.m. 9.9% of the day, above every peak hour.
    shape = corrected_shape(count_half_hour_shape(), am_share=0.121, pm_share=0.134)
    hourly = shape.reshape(24, 2).sum(axis=1)
    assert hourly.max() < 0.09
    assert hourly[7] > hourly[9]
    assert hourly[17] > hourly[19]


def test_vehicle_trips_are_person_trips_over_people_per_car() -> None:
    config = DemandFitConfig()
    assert trips_per_day(config) == pytest.approx(1_495_485 / 1.337 + 235_325 / 1.276)
    assert 1.29e6 < trips_per_day(config) < 1.32e6
