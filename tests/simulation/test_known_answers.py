"""Checks with known answers for the queue simulator (research/testing-qa/index.md)."""

from __future__ import annotations

import itertools
import math

import pytest
import torch

from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.policy import EXIT, TurnPolicy
from cs238_robotaxis.simulation.simulator import (
    IllegalMoveError,
    QueueSimulator,
    VehicleKind,
    VehicleState,
)
from cs238_robotaxis.tensors import int_list

from .builders import RoutePolicy, block_loop, crossroads, line


def _run(sim: QueueSimulator, policy: TurnPolicy, steps: int) -> dict[int, float]:
    """Run `steps` steps; return exit time per vehicle uid."""
    exits: dict[int, float] = {}
    for _ in range(steps):
        result = sim.step(policy)
        for uid in int_list(result.exited_uid):
            exits[uid] = result.time_s
    return exits


def test_free_flow_trip_time_is_length_over_speed() -> None:
    # Three 100 m segments at 10 m/s: 30 s of travel. Entry happens at the
    # end of the first step, and arrival is noticed at the first step at or
    # after it, so the measured time is within one step per segment.
    network = line(3)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    uid = policy.add(sim, [0, 1, 2, 3])
    exits = _run(sim, policy, 60)
    assert 30.0 <= exits[uid] <= 30.0 + 3 * sim.config.step_s


def test_conservation_at_every_step() -> None:
    network = line(4)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    exited = 0
    for step in range(400):
        if step < 150 and step % 2 == 0:
            policy.add(sim, [0, 1, 2, 3, 4])
        exited += len(sim.step(policy).exited_uid)
        on_or_waiting = sum(
            sim.count(s)
            for s in (
                VehicleState.ENTERING,
                VehicleState.TRAVELLING,
                VehicleState.QUEUED,
            )
        )
        assert sim.total_added == exited + on_or_waiting
    assert exited == sim.total_added == 75


def test_discharge_never_exceeds_capacity_and_storage_is_respected() -> None:
    # 1 lane: at most 1,800 vehicles per hour, 0.5 per second, leave a
    # segment. 100 vehicles wait to enter a 3-segment line at once.
    network = line(3, length_m=60.0)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    for _ in range(100):
        policy.add(sim, [0, 1, 2, 3])
    storage = sim.net.segment_storage
    exit_times: list[float] = []
    for _ in range(600):
        result = sim.step(policy)
        exit_times += [result.time_s] * len(result.exited_uid)
        on = (sim.vehicle_state == VehicleState.TRAVELLING) | (
            sim.vehicle_state == VehicleState.QUEUED
        )
        occupancy = torch.bincount(
            sim.vehicle_segment[on], minlength=sim.net.num_segments
        )
        assert bool((occupancy <= storage).all())
    assert len(exit_times) == 100
    # A plain queue is never a locked ring: nothing is released.
    assert sim.ring_releases == 0
    # Steady state: 2 s between exits (1,800 per hour), measured over 80.
    spacing = (exit_times[90] - exit_times[10]) / 80
    assert spacing == pytest.approx(2.0, abs=0.05)


def _fill_block_loop(
    config: SimulationConfig,
) -> tuple[QueueSimulator, RoutePolicy, list[int]]:
    """Three vehicles per side of a 2-vehicle block loop, each going 3 sides on."""
    network = block_loop()
    sim = QueueSimulator(network, config)
    policy = RoutePolicy(network)
    uids: list[int] = []
    for c in range(4):
        route = [(c + k) % 4 for k in range(5)] + [10 + (c + 4) % 4]
        uids += [policy.add(sim, route) for _ in range(3)]
    return sim, policy, uids


def test_block_loop_locks_without_ring_release() -> None:
    # Every side full, every first vehicle waiting for the next side: the
    # queue model's gridlock. Nothing ever moves again.
    sim, policy, uids = _fill_block_loop(
        SimulationConfig(ring_release_after_s=math.inf)
    )
    exits = _run(sim, policy, 3_000)
    assert len(exits) < len(uids)
    assert sim.ring_releases == 0


def test_ring_release_unlocks_the_block_loop_without_skipping_time() -> None:
    config = SimulationConfig()
    sim, policy, uids = _fill_block_loop(config)
    exits = _run(sim, policy, 3_000)
    assert set(uids) <= set(exits)
    assert sim.ring_releases > 0
    # Releases wait for a signal cycle of no movement: the ring turns at most
    # once per 60 s, so 12 vehicles need several minutes, not seconds.
    assert max(exits.values()) > 3 * config.ring_release_after_s


def test_red_discharges_nothing() -> None:
    network = crossroads(signal=True)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    for _ in range(40):
        policy.add(sim, [11, 1, 0, 2, 12])  # west arm, straight through
    approach = RoutePolicy.segment(sim, *[policy._index[n] for n in (1, 0)])  # pyright: ignore[reportPrivateUsage]
    for _ in range(300):
        green = bool(sim.signals.green(sim.time_s)[approach])
        before = sim.vehicle_segment == approach
        sim.step(policy)
        left = int(torch.count_nonzero(before & (sim.vehicle_segment != approach)))
        if not green:
            assert left == 0


def test_lone_vehicle_waits_no_extra_and_queue_spaces_at_all_way_headway() -> None:
    # All-way stop at junction 0. Two vehicles queued on the west approach
    # depart 3.9 s apart, which a 1 s step rounds up to 4 s.
    stops = [(1, 0), (2, 0), (3, 0), (4, 0)]
    network = crossroads(stopped=stops)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    a = policy.add(sim, [1, 0, 2, 12])
    b = policy.add(sim, [1, 0, 2, 12])
    exits = _run(sim, policy, 200)
    assert exits[b] - exits[a] == pytest.approx(4.0)


def test_all_way_stop_approaches_discharge_side_by_side() -> None:
    # Every approach busy: each releases one vehicle per 7.0 s (HCM headways
    # are per approach), so the junction passes about 4 per 7 s, about
    # 2,000 per hour, within the 1,450-2,000 cited in stop-control.md.
    stops = [(1, 0), (2, 0), (3, 0), (4, 0)]
    network = crossroads(stopped=stops)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    routes = {
        1: [11, 1, 0, 2, 12],
        2: [12, 2, 0, 1, 11],
        3: [13, 3, 0, 4, 14],
        4: [14, 4, 0, 3, 13],
    }
    uids = {
        arm: [policy.add(sim, route) for _ in range(12)]
        for arm, route in routes.items()
    }
    exits = _run(sim, policy, 900)
    for arm in routes:
        times = [exits[u] for u in uids[arm]]
        # Middle of the queue, while all four approaches are occupied.
        gaps = [b - a for a, b in itertools.pairwise(times[3:9])]
        assert gaps == pytest.approx([7.0] * len(gaps))
    first = min(exits[u] for arm in routes for u in uids[arm][3:9])
    last = max(exits[u] for arm in routes for u in uids[arm][3:9])
    per_hour = 4 * 6 / (last - first + 7.0) * 3600
    assert 1_900 < per_hour < 2_200


def test_all_way_stop_passes_the_turn_when_the_first_vehicle_is_blocked() -> None:
    # The west approach's vehicle wants a segment with no room, ever. The
    # south approach's vehicles must still take their turns (gridlock
    # diagnosis 2026-11-05: the blocked approach used to hold the junction).
    stops = [(1, 0), (2, 0), (3, 0), (4, 0)]
    network = crossroads(stopped=stops)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    full = RoutePolicy.segment(sim, *(policy._index[n] for n in (0, 2)))  # pyright: ignore[reportPrivateUsage]
    sim.net.segment_storage[full] = 0
    blocked = policy.add(sim, [1, 0, 2, 12])
    free = [policy.add(sim, [3, 0, 4, 14]) for _ in range(5)]
    exits = _run(sim, policy, 400)
    assert blocked not in exits
    assert all(uid in exits for uid in free)


def test_two_way_minor_street_with_no_major_traffic_leaves_one_per_follow_up() -> None:
    # Only the south approach is stopped; nothing on the major street.
    network = crossroads(stopped=[(3, 0)])
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    uids = [
        policy.add(sim, [13, 3, 0, 4, 14]) for _ in range(30)
    ]  # straight: t_f = 4.0 s
    exits = _run(sim, policy, 600)
    gaps = [exits[uids[i + 1]] - exits[uids[i]] for i in range(5, 25)]
    assert sum(gaps) / len(gaps) == pytest.approx(4.0, abs=0.1)


def test_two_way_minor_street_waits_for_gaps_in_major_traffic() -> None:
    """Minor-street spacing matches gap acceptance, with and without traffic."""

    def minor_spacing_s(major_every_s: int | None) -> float:
        network = crossroads(stopped=[(3, 0)])
        sim = QueueSimulator(network)
        policy = RoutePolicy(network)
        minor = [policy.add(sim, [13, 3, 0, 4, 14]) for _ in range(20)]
        exits: dict[int, float] = {}
        for step in range(900):
            if major_every_s is not None and step % major_every_s == 0:
                policy.add(sim, [11, 1, 0, 2, 12])
            result = sim.step(policy)
            for uid in int_list(result.exited_uid):
                exits[uid] = result.time_s
        times = sorted(exits[u] for u in minor)
        return (times[-1] - times[0]) / (len(times) - 1)

    # No major traffic: one vehicle per follow-up headway (4.0 s straight).
    assert minor_spacing_s(None) == pytest.approx(4.0, abs=0.2)
    # 900 vehicles per hour on the major street: c = v e^(-v t_c/3600) /
    # (1 - e^(-v t_f/3600)) = 411 per hour, one per 8.8 s.
    assert 7.0 < minor_spacing_s(4) < 10.5


def test_illegal_moves_raise() -> None:
    network = line(2)
    sim = QueueSimulator(network)

    class BadPolicy:
        def decide(
            self, simulator: QueueSimulator, vehicles: torch.Tensor
        ) -> torch.Tensor:
            del simulator
            return torch.full((len(vehicles),), 0, dtype=torch.int64) + 999_999

    sim.add_vehicles(torch.tensor([0]), torch.tensor([int(VehicleKind.CAR)]))
    with pytest.raises(IllegalMoveError):
        _run(sim, BadPolicy(), 30)


def test_private_car_cannot_enter_a_tunnel() -> None:
    import networkx as nx

    from .builders import _node, _road, finish  # pyright: ignore[reportPrivateUsage]

    graph: nx.MultiDiGraph[object] = nx.MultiDiGraph()
    for i in range(3):
        _node(graph, i, i * 300.0, 0.0)
    _road(graph, 0, 1, 300.0, two_way=True)
    _road(graph, 1, 2, 300.0, two_way=True)
    network = finish(graph, portals=[0, 2])
    sim = QueueSimulator(network)
    ramp = int(torch.nonzero(sim.net.segment_robotaxi_only).flatten()[0])
    with pytest.raises(IllegalMoveError):
        sim.add_vehicles(torch.tensor([ramp]), torch.tensor([int(VehicleKind.CAR)]))
    sim.add_vehicles(torch.tensor([ramp]), torch.tensor([int(VehicleKind.ROBOTAXI)]))


def test_same_seed_gives_identical_runs() -> None:
    def run(seed: int) -> list[float]:
        network = crossroads(signal=True)
        sim = QueueSimulator(network, SimulationConfig(seed=seed))
        policy = RoutePolicy(network)
        for _ in range(30):
            policy.add(sim, [11, 1, 0, 2, 12])
            policy.add(sim, [13, 3, 0, 4, 14])
        times: list[float] = []
        for _ in range(400):
            result = sim.step(policy)
            times += [result.time_s] * len(result.exited_uid)
        return times

    assert run(0) == run(0)
    assert run(0) != run(1)  # a different seed changes the signal offsets


def test_exit_is_a_valid_choice_mid_route() -> None:
    network = line(3)
    sim = QueueSimulator(network)

    class ExitAtFirstJunction:
        def decide(
            self, simulator: QueueSimulator, vehicles: torch.Tensor
        ) -> torch.Tensor:
            del simulator
            return torch.full((len(vehicles),), EXIT, dtype=torch.int64)

    sim.add_vehicles(torch.tensor([0]), torch.tensor([0]))
    exited = sum(len(sim.step(ExitAtFirstJunction()).exited_uid) for _ in range(20))
    assert exited == 1
