"""Route rows computed by workers in shared memory equal the in-process rows."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest
import torch

from cs238_robotaxis.network.road_network import RoadNetwork
from cs238_robotaxis.policies.routing import RoutingTables
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.network_tensors import NetworkTensors

from ..simulation.builders import crossroads, line_with_tunnel


def _tables(
    network: RoadNetwork, workers: int, estimates: list[torch.Tensor]
) -> list[np.ndarray]:
    """Both tables, every row, after each refresh in turn."""
    net = NetworkTensors.from_network(network, SimulationConfig())
    routing = RoutingTables(net, workers=workers)
    every = np.arange(net.num_junctions)
    snapshots: list[np.ndarray] = []
    try:
        for estimate in estimates:
            # Some rows prefetched in the background (ignored in-process).
            prefetch = {"car": every[2:5], "robotaxi": every[::2]}
            routing.refresh(estimate, 0.0, prefetch)
            # The same rows prefetched twice are computed once (regression:
            # a duplicate in one worker task broke the bookkeeping).
            routing.prefetch(np.concatenate([every[:3], every[:3]]), robotaxi=False)
            routing.prefetch(every[:3], robotaxi=False)
            # Some rows asked one at a time (main process), some in bulk.
            routing.ensure(every[:2], robotaxi=False)
            routing.ensure(every, robotaxi=False)
            routing.ensure(every, robotaxi=True)
            snapshots += [routing.car_table.copy(), routing.robotaxi_table.copy()]
    finally:
        routing.close()
    return snapshots


@pytest.mark.parametrize("build", [crossroads, line_with_tunnel])
def test_worker_rows_equal_in_process_rows_bit_for_bit(
    build: Callable[[], RoadNetwork],
) -> None:
    network = build()
    net = NetworkTensors.from_network(network, SimulationConfig())
    generator = torch.Generator().manual_seed(0)
    estimates = [
        net.segment_travel_time_s
        * (1 + torch.rand(net.num_segments, generator=generator))
        for _ in range(3)
    ]
    in_process = _tables(network, 1, estimates)
    with_workers = _tables(network, 2, estimates)
    for a, b in zip(in_process, with_workers, strict=True):
        assert np.array_equal(a, b)
    # The estimates differ, so later refreshes really recompute (and the
    # prefetched rows of the old snapshot are not kept).
    assert not np.array_equal(in_process[0], in_process[2])


def test_without_tunnels_the_robotaxi_table_is_the_car_table() -> None:
    net = NetworkTensors.from_network(crossroads(), SimulationConfig())
    routing = RoutingTables(net, workers=1)
    routing.refresh(net.segment_travel_time_s, 0.0)
    assert routing.robotaxi_table is routing.car_table
    tunnel = NetworkTensors.from_network(line_with_tunnel(), SimulationConfig())
    routing = RoutingTables(tunnel, workers=1)
    routing.refresh(tunnel.segment_travel_time_s, 0.0)
    assert routing.robotaxi_table is not routing.car_table
