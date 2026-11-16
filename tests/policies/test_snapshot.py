"""A day saved and resumed continues exactly as the uninterrupted day."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cs238_robotaxis.policies import snapshot
from cs238_robotaxis.policies.scripted_day import ScriptedDay

from .test_scripted import _day  # pyright: ignore[reportPrivateUsage]


def _vehicles(day: ScriptedDay) -> dict[str, np.ndarray]:
    sim = day.sim
    return {
        "state": sim.vehicle_state.numpy(),
        "segment": sim.vehicle_segment.numpy(),
        "movement": sim.vehicle_movement.numpy(),
        "uid": sim.vehicle_uid.numpy(),
        "ready": sim.vehicle_ready_s.numpy(),
        "estimate": sim.segment_travel_estimate_s.numpy(),
        "taxi_state": day.taxi_state,
        "taxi_slot": day.taxi_slot,
    }


# 900 s is a routing refresh time (every 300 s); 1,000 s falls between two.
@pytest.mark.parametrize("at_s", [900.0, 1_000.0])
def test_resumed_day_equals_the_uninterrupted_day(tmp_path: Path, at_s: float) -> None:
    # Three robotaxis for a request every 50 s: busy, so assignments,
    # denials and drivers all occur after the snapshot.
    whole = _day(fleet=3, patience_s=600.0)
    expected = whole.run()
    expected_vehicles = _vehicles(whole)

    first = _day(fleet=3, patience_s=600.0)
    snapshot.advance(first, at_s)
    snapshot.save(first, tmp_path / "day.pkl", {"test": True})
    first.routing.close()
    resumed = snapshot.load(tmp_path / "day.pkl")
    assert resumed.sim.time_s == at_s
    result = resumed.run()

    pd.testing.assert_frame_equal(result.trips, expected.trips)
    assert result.end_time_s == expected.end_time_s
    for name, array in _vehicles(resumed).items():
        assert np.array_equal(array, expected_vehicles[name]), name
    assert len(result.trips) > 20
    assert (result.trips["mode"] == 1).sum() > 5  # robotaxi trips happened


def test_window_runs_every_trip_to_its_end(tmp_path: Path) -> None:
    day = _day(fleet=3, patience_s=600.0)
    snapshot.advance(day, 600.0)
    snapshot.save(day, tmp_path / "day.pkl")
    day.routing.close()
    window = snapshot.window_config(day.config, end_s=1_200.0, finish_s=1_800.0)
    resumed = snapshot.load(tmp_path / "day.pkl", window)
    result = resumed.run()
    summary = snapshot.window_summary(result.trips, 600.0, 1_200.0)
    assert summary["travelled"] > 5
    assert summary["unfinished"] == 0
    assert result.trips["request_s"].max() < 1_200.0  # requests stop at the end
    # It ended when the last trip did, not when the robotaxis were home.
    assert result.end_time_s <= result.trips["arrival_s"].max() + 1.0
