"""Small networks and a route-following policy for simulator tests."""

from __future__ import annotations

from typing import Any

import networkx as nx
import numpy as np
import torch
from torch import Tensor

from cs238_robotaxis.geo import (
    METRES_PER_DEGREE_LAT,
    METRES_PER_DEGREE_LON,
    REFERENCE_LAT,
    REFERENCE_LON,
)
from cs238_robotaxis.network.assemble import assemble
from cs238_robotaxis.network.control import apply_stop_control
from cs238_robotaxis.network.road_network import RoadNetwork
from cs238_robotaxis.network.tunnels import add_tunnels
from cs238_robotaxis.simulation.policy import EXIT
from cs238_robotaxis.simulation.simulator import QueueSimulator
from cs238_robotaxis.tensors import int_list


def _node(graph: nx.MultiDiGraph[Any], node: int, x_m: float, y_m: float) -> None:
    graph.add_node(
        node,
        x=REFERENCE_LON + x_m / METRES_PER_DEGREE_LON,
        y=REFERENCE_LAT + y_m / METRES_PER_DEGREE_LAT,
    )


def _road(
    graph: nx.MultiDiGraph[Any],
    u: int,
    v: int,
    length_m: float,
    speed_mph: float = 22.369362920544,  # 10 m/s
    lanes: int = 1,
    two_way: bool = False,
) -> None:
    for a, b in [(u, v), (v, u)] if two_way else [(u, v)]:
        graph.add_edge(
            a,
            b,
            length=length_m,
            name=f"road {min(u, v)}-{max(u, v)}",
            osmid=1000 + min(u, v),
            oneway=not two_way,
            reversed=False,
            kind="surface",
            lanes_per_direction=lanes,
            speed_mph=speed_mph,
            speed_source="default",
        )


def finish(
    graph: nx.MultiDiGraph[Any],
    signals: dict[int, int] | None = None,
    stopped: list[tuple[int, int]] | None = None,
    portals: list[int] | None = None,
    depots: list[int] | None = None,
) -> RoadNetwork:
    """Assemble, then apply stop signs on the (from, to) node pairs given."""
    portals = portals or []
    tunnel_nodes: dict[str, list[int]] = {"inbound": [], "outbound": []}
    if portals:
        tunnel_nodes = add_tunnels(
            graph, portals, 35.0, ramp_length_m=50.0, ramp_speed_mph=25.0
        )
    signals = signals or {}
    num_signals = max(signals.values(), default=-1) + 1
    network = assemble(
        graph,
        junction_signal_by_node=signals,
        signal_lon=np.zeros(num_signals),
        signal_lat=np.zeros(num_signals),
        signal_names=tuple(f"s{i}" for i in range(num_signals)),
        signal_ids=tuple(str(i) for i in range(num_signals)),
        portal_nodes=portals,
        portal_names=tuple(f"p{i}" for i in range(len(portals))),
        tunnel_nodes=tunnel_nodes,
        depot_nodes=depots or [],
        depot_names=tuple(f"d{i}" for i in range(len(depots or []))),
        tunnel_min_headway_s=1.0,
        straight_max_deg=30.0,
        u_turn_min_deg=150.0,
    )
    sign = np.zeros(network.num_segments, dtype=bool)
    index = {int(osm): i for i, osm in enumerate(network.junction_osm_id)}
    for u, v in stopped or []:
        match = np.flatnonzero(
            (network.segment_from == index[u]) & (network.segment_to == index[v])
        )
        sign[match] = True
    network, _ = apply_stop_control(network, sign)
    return network


def line(segments: int, length_m: float = 100.0, lanes: int = 1) -> RoadNetwork:
    """Junctions 0..segments along x, one-way eastbound, 10 m/s."""
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    for i in range(segments + 1):
        _node(graph, i, i * length_m, 0.0)
    for i in range(segments):
        _road(graph, i, i + 1, length_m, lanes=lanes)
    return finish(graph)


def crossroads(
    signal: bool = False,
    stopped: list[tuple[int, int]] | None = None,
    depots: list[int] | None = None,
) -> RoadNetwork:
    """A four-way junction 0 with arms 1 (west), 2 (east), 3 (south), 4 (north).

    Every arm is two-way and 200 m long, and each arm's far end continues 200
    m further (nodes 11, 12, 13, 14) so vehicles have somewhere to go.
    """
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    _node(graph, 0, 0.0, 0.0)
    arms = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}
    for arm, (dx, dy) in arms.items():
        _node(graph, arm, 200.0 * dx, 200.0 * dy)
        _node(graph, 10 + arm, 400.0 * dx, 400.0 * dy)
        _road(graph, arm, 0, 200.0, two_way=True)
        _road(graph, 10 + arm, arm, 200.0, two_way=True)
    return finish(
        graph, signals={0: 0} if signal else None, stopped=stopped, depots=depots
    )


def block_loop(side_m: float = 15.0) -> RoadNetwork:
    """A one-way loop round a block, 0 -> 1 -> 2 -> 3 -> 0, with an exit at each corner.

    Corners are `side_m` apart (15 m: two vehicles fit on each side). Each
    corner c also has a one-way road out to node 10 + c, 200 m long.
    """
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    corners = [(0.0, 0.0), (side_m, 0.0), (side_m, side_m), (0.0, side_m)]
    for c, (x, y) in enumerate(corners):
        _node(graph, c, x, y)
        dx, dy = x - side_m / 2, y - side_m / 2
        _node(graph, 10 + c, x + dx / abs(dx) * 141.0, y + dy / abs(dy) * 141.0)
    for c in range(4):
        _road(graph, c, (c + 1) % 4, side_m)
        _road(graph, c, 10 + c, 200.0)
    return finish(graph)


def line_with_tunnel() -> RoadNetwork:
    """A two-way street 0-1-2-3-4, 100 m per block, with a tunnel from 0 to 4."""
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    for i in range(5):
        _node(graph, i, i * 100.0, 0.0)
    for i in range(4):
        _road(graph, i, i + 1, 100.0, two_way=True)
    return finish(graph, portals=[0, 4])


class RoutePolicy:
    """Follows a fixed list of junctions per vehicle, then exits."""

    def __init__(self, network: RoadNetwork) -> None:
        self._index = {int(osm): i for i, osm in enumerate(network.junction_osm_id)}
        self._routes: dict[int, list[int]] = {}  # vehicle uid -> remaining junctions

    def add(
        self, simulator: QueueSimulator, osm_nodes: list[int], kind: int = 0
    ) -> int:
        """Add one vehicle that drives through `osm_nodes`; return its uid."""
        junctions = [self._index[n] for n in osm_nodes]
        segment = self.segment(simulator, junctions[0], junctions[1])
        slot = simulator.add_vehicles(torch.tensor([segment]), torch.tensor([kind]))
        uid = int(simulator.vehicle_uid[slot][0])
        self._routes[uid] = junctions[2:]
        return uid

    @staticmethod
    def segment(simulator: QueueSimulator, a: int, b: int) -> int:
        net = simulator.net
        match = torch.nonzero((net.segment_from == a) & (net.segment_to == b)).flatten()
        return int(match[0])

    def decide(self, simulator: QueueSimulator, vehicles: Tensor) -> Tensor:
        moves = torch.full((len(vehicles),), EXIT, dtype=torch.int64)
        for i, slot in enumerate(int_list(vehicles)):
            uid = int(simulator.vehicle_uid[slot])
            remaining = self._routes[uid]
            if not remaining:
                continue
            here = int(simulator.vehicle_segment[slot])
            nxt = self.segment(
                simulator, int(simulator.net.segment_to[here]), remaining.pop(0)
            )
            moves[i] = simulator.net.movement_between(
                torch.tensor([here]), torch.tensor([nxt])
            )[0]
        return moves
