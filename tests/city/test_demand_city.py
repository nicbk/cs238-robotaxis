"""One sampled day from the fitted demand model (city tier)."""

from __future__ import annotations

import json

import numpy as np
import pytest
import torch

from cs238_robotaxis.demand.build import DEFAULT, load_or_fit, trips_per_day
from cs238_robotaxis.demand.sampler import DemandSampler
from cs238_robotaxis.demand.seeds import day_seed

pytestmark = pytest.mark.city

DAY_S = 86_400


@pytest.fixture(scope="module")
def sampled_day() -> dict[str, np.ndarray]:
    model, directory = load_or_fit()
    sampler = DemandSampler(model, day_seed(0, "eval", 0))
    half_hour = np.zeros(48)
    od = np.zeros((5, 12, 12))
    for t in range(DAY_S):
        requests = sampler.step(float(t), 1.0)
        n = len(requests.period)
        if n == 0:
            continue
        clock_half_hour = int(((3 * 3600 + t) % DAY_S) // 1800)
        half_hour[clock_half_hour] += n
        index = (
            requests.period * 144
            + requests.origin_district * 12
            + requests.destination_district
        )
        od += torch.bincount(index, minlength=5 * 144).reshape(5, 12, 12).numpy()
    report = json.loads((directory / "report.json").read_text())
    targets = np.array(
        [report["periods"][p]["target_od_shares"] for p in model.period_names]
    )
    return {"half_hour": half_hour, "od": od, "targets": targets}


def test_daily_total(sampled_day: dict[str, np.ndarray]) -> None:
    # Vehicle trips: 1.73M person trips over people per car (demand-model.md,
    # item 12), about 1.30M.
    expected = trips_per_day(DEFAULT)
    assert sampled_day["half_hour"].sum() == pytest.approx(expected, rel=0.005)


def test_peak_shares_match_the_cmp_counts(sampled_day: dict[str, np.ndarray]) -> None:
    shares = sampled_day["half_hour"] / sampled_day["half_hour"].sum()
    assert shares[14:18].sum() == pytest.approx(0.1206, abs=0.002)  # 7:00-9:00
    assert shares[33:37].sum() == pytest.approx(0.1338, abs=0.002)  # 16:30-18:30


def test_district_flows_match_each_periods_target(
    sampled_day: dict[str, np.ndarray],
) -> None:
    od, targets = sampled_day["od"], sampled_day["targets"]
    for p in range(5):
        sampled = od[p] / od[p].sum()
        assert 0.5 * np.abs(sampled - targets[p]).sum() < 0.03


def test_trips_stay_in_their_district_far_more_than_with_independent_draws(
    sampled_day: dict[str, np.ndarray],
) -> None:
    od = sampled_day["od"].sum(0)
    same = np.trace(od) / od.sum()
    independent = (od.sum(1) @ od.sum(0)) / od.sum() ** 2
    assert same > 0.22
    assert independent < 0.12
