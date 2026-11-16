"""Predictive dispatch (experiment A) on a small busy network."""

from __future__ import annotations

import numpy as np
import pytest

from cs238_robotaxis.policies.predictive_dispatch import (
    POLICIES,
    PredictiveDay,
    TravelTimeBelief,
)
from cs238_robotaxis.policies.scripted_day import DayConfig, TaxiState
from cs238_robotaxis.policies.trips import TripMode

from ..simulation.builders import crossroads
from .test_scripted import _toy_demand  # pyright: ignore[reportPrivateUsage]


def _day(
    policy: str, belief: TravelTimeBelief | None, parking_s: float = 3_600.0
) -> PredictiveDay:
    config = DayConfig(
        fleet_size=3,
        patience_s=600.0,
        day_s=1_800.0,
        finish_s=1_800.0,
        routing_workers=1,
        depot_split_samples=2_000,
    )
    day = PredictiveDay(
        crossroads(depots=[0, 12]), _toy_demand(0.02), day_seed=3, config=config
    )
    # A large parking time makes every robotaxi worth offering ("aligned").
    day.configure(policy, belief, seed=0, parking_s=parking_s)
    return day


def _belief(ratio: float) -> TravelTimeBelief:
    """A well-determined belief: actual = ratio x estimate, log-noise 0.05.

    Fitted on 2,000 legs, like the real belief (about 20,000), so its
    predictive tails are near-normal; a belief from a handful of legs keeps
    the prior's heavy tails and its sampled means are unstable.
    """
    rng = np.random.default_rng(1)
    estimate = rng.uniform(30, 900, 2_000)
    x = TravelTimeBelief.features(estimate, 0.0)
    return TravelTimeBelief.fit(
        x, np.log(ratio * estimate) + rng.normal(0, 0.05, 2_000)
    )


def test_belief_recovers_a_known_bias() -> None:
    # Actual times are 1.5x the estimate with log-noise 0.2: the fit must
    # find log(1.5) and slope 1, and the predictive spread must be about 0.2.
    rng = np.random.default_rng(0)
    estimate = rng.uniform(30, 600, 5_000)
    x = TravelTimeBelief.features(estimate, rng.uniform(0, 1, 5_000))
    log_actual = np.log(1.5 * estimate) + rng.normal(0, 0.2, 5_000)
    belief = TravelTimeBelief.fit(x, log_actual)
    assert belief.mean[0] == pytest.approx(np.log(1.5), abs=0.05)
    assert belief.mean[1] == pytest.approx(1.0, abs=0.01)
    draws = belief.sample(
        TravelTimeBelief.features(np.array([100.0]), 0.5), 20_000, rng
    )
    assert np.std(np.log(draws)) == pytest.approx(0.2, abs=0.01)
    assert np.median(draws) == pytest.approx(150.0, rel=0.03)


@pytest.mark.parametrize("policy", POLICIES)
def test_every_policy_finishes_every_trip(policy: str) -> None:
    day = _day(policy, _belief(1.1))
    trips = day.run().trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    assert len(travelled) > 20
    assert (travelled["arrival_s"] >= 0).all()
    taxi = travelled[travelled["mode"] == int(TripMode.ROBOTAXI)]
    assert (taxi["pickup_s"] >= taxi["request_s"]).all()
    assert (taxi["arrival_s"] >= taxi["pickup_s"]).all()
    assert (day.taxi_next_trip == -1).all()  # no passenger left queued
    assert (day.taxi_state == int(TaxiState.DEPOT)).all()
    if policy in ("plugin", "mean", "risk", "aligned"):
        # Three robotaxis for a request every 50 s: some are chained.
        assert day.counts["busy"] > 0
    else:
        assert day.counts["busy"] == 0


def test_aligned_offers_no_robotaxi_that_loses_to_driving() -> None:
    # With no parking time, a robotaxi trip (wait + ride) can never beat
    # driving the same route: nothing is offered and everyone drives.
    day = _day("aligned", _belief(1.0), parking_s=0.0)
    trips = day.run().trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    assert len(travelled) > 20
    assert (travelled["mode"] == int(TripMode.CAR)).all()
    assert day.counts["declined"] == len(travelled)
