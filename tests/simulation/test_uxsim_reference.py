"""Agreement with UXsim on small networks (research/testing-qa/index.md).

UXsim 1.15.1 (kinematic wave, Newell's model) and this queue simulator are
given the same road: 10 m/s, 7.5 m per vehicle per lane at jam, and 1,800
vehicles per hour per lane. UXsim's capacity is 1 / (reaction time + jam
spacing / free speed), so a reaction time of 1.25 s gives 0.5 vehicles per
second per lane. Both report travel time from when a vehicle wants to start
(including any wait to enter) to when it leaves.

Tolerance: 10% on mean travel time and on completed trips. This is the
agent's choice, awaiting the author (research/simulation/queue-simulator.md).
"""

# UXsim ships no type stubs and annotates some float parameters as int, so
# these checks are relaxed in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
# pyright: reportArgumentType=false

from __future__ import annotations

from typing import Any

import networkx as nx
import pytest

from cs238_robotaxis.simulation.simulator import QueueSimulator
from cs238_robotaxis.tensors import int_list

from .builders import RoutePolicy, _node, _road, finish  # pyright: ignore[reportPrivateUsage]

LENGTH_M = 500.0
SPEED_MPS = 10.0
TOLERANCE = 0.10


def _uxsim(
    lanes: list[int], flow_per_s: float, demand_s: float, horizon_s: float
) -> tuple[float, int]:
    import uxsim

    world = uxsim.World(
        name="",
        deltan=1,
        reaction_time=1.25,
        tmax=horizon_s,
        print_mode=0,
        save_mode=0,
        show_mode=0,
        random_seed=0,
    )
    for i in range(len(lanes) + 1):
        world.addNode(f"n{i}", i * LENGTH_M, 0.0)
    for i, n in enumerate(lanes):
        world.addLink(
            f"l{i}",
            f"n{i}",
            f"n{i + 1}",
            LENGTH_M,
            free_flow_speed=SPEED_MPS,
            jam_density_per_lane=1 / 7.5,
            number_of_lanes=n,
        )
    world.adddemand("n0", f"n{len(lanes)}", 0.0, demand_s, flow_per_s)
    world.exec_simulation()
    world.analyzer.basic_analysis()
    return float(world.analyzer.average_travel_time), int(world.analyzer.trip_completed)


def _ours(
    lanes: list[int], flow_per_s: float, demand_s: float, horizon_s: float
) -> tuple[float, int]:
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    for i in range(len(lanes) + 1):
        _node(graph, i, i * LENGTH_M, 0.0)
    for i, n in enumerate(lanes):
        _road(graph, i, i + 1, LENGTH_M, lanes=n)
    network = finish(graph)
    sim = QueueSimulator(network)
    policy = RoutePolicy(network)
    started: dict[int, float] = {}
    times: list[float] = []
    carry = 0.0
    route = list(range(len(lanes) + 1))
    while sim.time_s < horizon_s:
        if sim.time_s < demand_s:
            carry += flow_per_s * sim.config.step_s
            while carry >= 1.0:
                started[policy.add(sim, route)] = sim.time_s
                carry -= 1.0
        result = sim.step(policy)
        times += [result.time_s - started[u] for u in int_list(result.exited_uid)]
    return sum(times) / len(times), len(times)


@pytest.mark.parametrize(
    ("name", "lanes", "flow_per_s"),
    [
        ("below capacity", [1, 1, 1], 0.25),  # 900 per hour on a 1,800 road
        ("bottleneck", [2, 1, 1], 0.75),  # 2,700 per hour into 1,800
    ],
)
def test_mean_travel_time_and_throughput_agree_with_uxsim(
    name: str, lanes: list[int], flow_per_s: float
) -> None:
    demand_s, horizon_s = 600.0, 1800.0
    ux_time, ux_done = _uxsim(lanes, flow_per_s, demand_s, horizon_s)
    our_time, our_done = _ours(lanes, flow_per_s, demand_s, horizon_s)
    uxsim_result = f"UXsim {ux_time:.1f} s, {ux_done} trips"
    our_result = f"ours {our_time:.1f} s, {our_done} trips"
    print(f"{name}: {uxsim_result}; {our_result}")
    assert our_done == pytest.approx(ux_done, rel=TOLERANCE)
    assert our_time == pytest.approx(ux_time, rel=TOLERANCE)
