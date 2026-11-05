"""The scripted day's first hour on the full city (city tier)."""

from __future__ import annotations

import pytest

from cs238_robotaxis.demand.build import load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.policies.trips import TripMode

pytestmark = pytest.mark.city


def test_first_hour_serves_early_morning_demand_by_robotaxi() -> None:
    network, _ = load_or_build()
    demand, _ = load_or_fit()
    config = DayConfig(day_s=3_600.0, finish_s=3_600.0)
    result = ScriptedDay(network, demand, day_seed(0, "eval", 0), config=config).run()
    trips = result.trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    # About 900 requests between 3 and 4 a.m., with 5,700 robotaxis idle:
    # all are served by robotaxi and finish.
    assert len(travelled) > 500
    assert (travelled["mode"] == int(TripMode.ROBOTAXI)).mean() > 0.95
    assert (travelled["arrival_s"] >= 0).all()
    # A human takes a robotaxi only if its quoted ETA is within 10 minutes
    # (the total wait can be longer: they cancel only if the ETA rises above).
    by_robotaxi = travelled["mode"] == int(TripMode.ROBOTAXI)
    assert travelled.loc[by_robotaxi, "quoted_eta_s"].max() <= 600.0
    assert travelled["used_tunnel"].sum() > 0
