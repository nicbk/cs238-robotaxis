"""Signal priority, allocation order and U-turn rules."""

from __future__ import annotations

from typing import Any

import networkx as nx
import pytest
import torch

from cs238_robotaxis.network.road_network import SegmentKind, Turn
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.grouping import (
    allocate_in_priority_order,
    rank_within_groups,
)
from cs238_robotaxis.simulation.simulator import IllegalMoveError, QueueSimulator
from cs238_robotaxis.tensors import int_list

from .builders import _node, _road, crossroads, finish  # pyright: ignore[reportPrivateUsage]


def test_rank_within_groups_docstring_example() -> None:
    ranks = rank_within_groups(
        torch.tensor([5, 5, 2, 5]), torch.tensor([30, 10, 7, 20])
    )
    assert int_list(ranks) == [2, 0, 0, 1]


def test_allocation_serves_lowest_priority_first() -> None:
    granted = allocate_in_priority_order(
        torch.tensor([0, 0, 0, 1]),
        torch.tensor([1, 0, 2, 0]),
        torch.tensor([2, 2, 2, 5]),
        torch.tensor([3, 4]),
    )
    assert int_list(granted) == [1, 2, 0, 4]


def _portal_with_cross_street() -> Any:
    """Corridor 0-1-2 east-west with a tunnel under it; a cross street at 0."""
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    for node, (x, y) in {
        0: (0, 0),
        1: (300, 0),
        2: (600, 0),
        3: (0, -200),
        4: (0, 200),
        5: (-200, 0),
    }.items():
        _node(graph, node, float(x), float(y))
    _road(graph, 5, 0, 200.0, two_way=True)
    _road(graph, 0, 1, 300.0, two_way=True)
    _road(graph, 1, 2, 300.0, two_way=True)
    _road(graph, 3, 0, 200.0, two_way=True)
    _road(graph, 0, 4, 200.0, two_way=True)
    return finish(graph, signals={0: 0}, portals=[0, 2])


@pytest.mark.parametrize("priority", [True, False])
def test_portal_corridor_phase_gets_ten_more_seconds(priority: bool) -> None:
    network = _portal_with_cross_street()
    sim = QueueSimulator(network, SimulationConfig(portal_signal_priority=priority))
    net, plans = sim.net, sim.signals
    portal = int(network.portal_junction[0])
    ramp_in = torch.nonzero(
        (net.segment_kind == int(SegmentKind.RAMP)) & (net.segment_to == portal)
    ).flatten()
    corridor_phase = int(plans.segment_phase[ramp_in[0]])
    phase_a = float(plans.phase_a_s[0])
    corridor_s = phase_a if corridor_phase == 0 else 60.0 - phase_a
    # Equal one-lane streets split 30/30; priority makes it 40/20.
    assert corridor_s == (40.0 if priority else 30.0)


def test_u_turn_is_refused_except_at_a_dead_end() -> None:
    network = crossroads()
    sim = QueueSimulator(network)
    net = sim.net
    u_turn = net.movement_turn == int(Turn.U_TURN)
    # At junction 0 every approach has other exits, so its U-turns are illegal.
    at_centre = net.segment_to[net.movement_from] == 0
    assert not bool(net.movement_legal[u_turn & at_centre].any())
    # The arms' far ends (11-14) are dead ends: there the U-turn is legal.
    assert bool(net.movement_legal[u_turn & ~at_centre].any())

    illegal = int(torch.nonzero(u_turn & at_centre).flatten()[0])
    start = int(net.movement_from[illegal])

    class UTurner:
        def decide(
            self, simulator: QueueSimulator, vehicles: torch.Tensor
        ) -> torch.Tensor:
            del simulator
            return torch.full((len(vehicles),), illegal, dtype=torch.int64)

    sim.add_vehicles(torch.tensor([start]), torch.tensor([0]))
    policy = UTurner()
    with pytest.raises(IllegalMoveError, match="U-turn"):
        _steps(sim, policy, 40)


def _steps(sim: QueueSimulator, policy: Any, n: int) -> None:
    for _ in range(n):
        sim.step(policy)
