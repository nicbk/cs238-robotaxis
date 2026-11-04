"""The queue simulator on the full San Francisco network (city tier)."""

from __future__ import annotations

import time

import pytest
import torch

from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.simulation.simulator import QueueSimulator, VehicleState

from .random_turns import RandomTurnPolicy

pytestmark = pytest.mark.city


def test_ten_minutes_of_city_traffic_conserve_vehicles_and_respect_storage() -> None:
    network, _ = load_or_build()
    sim = QueueSimulator(network, initial_capacity=1 << 15)
    policy = RandomTurnPolicy(sim, hops=20)
    generator = torch.Generator().manual_seed(0)
    surface = torch.nonzero(sim.net.segment_kind == 0).flatten()
    exited = 0
    started = time.time()
    for _ in range(600):
        segments = surface[torch.randint(len(surface), (15,), generator=generator)]
        sim.add_vehicles(segments, torch.zeros(15, dtype=torch.int64))
        exited += len(sim.step(policy).exited_uid)
        on = (sim.vehicle_state == VehicleState.TRAVELLING) | (
            sim.vehicle_state == VehicleState.QUEUED
        )
        occupancy = torch.bincount(
            sim.vehicle_segment[on], minlength=sim.net.num_segments
        )
        assert bool((occupancy <= sim.net.segment_storage).all())
    on_network = sim.count(VehicleState.TRAVELLING) + sim.count(VehicleState.QUEUED)
    waiting = sim.count(VehicleState.ENTERING)
    assert sim.total_added == exited + on_network + waiting
    assert exited > 4_000  # traffic flows: 15 new cars per second, 20 junctions each
    # Speed: measured 3.5 s per 600 steps at this load on 4 CPUs (2026-11-04).
    assert time.time() - started < 60.0
