"""Scripted policies on small networks, with known answers."""

# networkx is only partly typed; relaxed in this test file only.
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false

from __future__ import annotations

import networkx as nx
import numpy as np
import pytest
import torch

from cs238_robotaxis.demand.model import DemandModel
from cs238_robotaxis.policies.routing import RoutingTables
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay, TaxiState
from cs238_robotaxis.policies.trips import TripMode
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.network_tensors import NetworkTensors
from cs238_robotaxis.tensors import int_list

from ..network.test_assemble import toy_network
from ..simulation.builders import crossroads


def test_table_times_and_followed_routes_match_networkx_on_the_turn_graph() -> None:
    """Fastest legal routes, checked against networkx on the same turn graph.

    The reference graph has one node per segment and one edge per legal
    movement, weighing the next segment's travel time, plus a sink per
    junction; a route may not use a forbidden U-turn.
    """
    network = toy_network(with_tunnel=False)
    net = NetworkTensors.from_network(network, SimulationConfig())
    routing = RoutingTables(net, workers=1)
    weight = net.segment_travel_time_s
    routing.refresh(weight, 0.0)
    graph: nx.DiGraph[tuple[str, int]] = nx.DiGraph()
    for m in int_list(torch.nonzero(net.movement_legal).flatten()):
        a, b = int(net.movement_from[m]), int(net.movement_to[m])
        graph.add_edge(("s", a), ("s", b), w=float(weight[b]))
    for s in range(net.num_segments):
        graph.add_edge(("s", s), ("j", int(net.segment_to[s])), w=0.0)
    for s in range(net.num_segments):
        for d in range(net.num_junctions):
            expected = float(
                nx.shortest_path_length(graph, ("s", s), ("j", d), weight="w")
            )  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
            got = float(
                routing.time_from_segment_end(
                    torch.tensor([s]), torch.tensor([d]), robotaxi=False
                )[0]
            )
            assert got == pytest.approx(expected, rel=1e-5, abs=1e-6)  # float32 tables
            if int(net.segment_to[s]) == d:
                continue
            # Follow the turns the policy takes; the total must be optimal.
            segment, total = s, 0.0
            while int(net.segment_to[segment]) != d:
                move = routing.next_movement(
                    torch.tensor([segment]),
                    torch.tensor([d]),
                    torch.tensor([False]),
                    weight,
                )
                assert bool(net.movement_legal[move[0]])
                segment = int(net.movement_to[move[0]])
                total += float(weight[segment])
            assert total == pytest.approx(expected, rel=1e-5, abs=1e-6)


def _toy_demand(rate_per_s: float) -> DemandModel:
    """Trips between the four arm ends of the crossroads network (+-400 m)."""
    ends = np.array([[-400.0, 0.0], [400.0, 0.0], [0.0, -400.0], [0.0, 400.0]])
    p, k = 5, 4
    cov = np.tile(np.eye(2) * 5.0**2, (p, k, 1, 1))
    return DemandModel(
        origin_weights=np.full((p, k), 0.25),
        origin_means=np.tile(ends, (p, 1, 1)),
        origin_covariances=cov,
        destination_means=np.tile(ends, (p, 1, 1)),
        destination_covariances=cov,
        destination_weights=np.full((p, 1, k), 0.25),
        rate_times_s=np.array([0.0, 86_400.0]),
        rate_per_s=np.array([rate_per_s, rate_per_s]),
        raster_grid=np.zeros((20, 20), dtype=np.int64),
        raster_origin_m=np.array([-500.0, -500.0]),
        raster_cell_m=50.0,
        trips_per_day=rate_per_s * 86_400.0,
        district_names=("only",),
        period_names=("a", "b", "c", "d", "e"),
    )


def _day(fleet: int, patience_s: float, robotaxis: bool = True) -> ScriptedDay:
    network = crossroads(depots=[0, 12])
    config = DayConfig(
        fleet_size=fleet,
        patience_s=patience_s,
        day_s=1_800.0,
        finish_s=1_800.0,
        routing_workers=1,
        depot_split_samples=2_000,
        robotaxis=robotaxis,
    )
    return ScriptedDay(network, _toy_demand(0.02), day_seed=3, config=config)


def test_uncongested_day_delivers_every_passenger_by_robotaxi() -> None:
    day = _day(fleet=20, patience_s=1_200.0)
    trips = day.run().trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    assert len(travelled) > 10
    assert (travelled["mode"] == int(TripMode.ROBOTAXI)).all()
    assert (travelled["arrival_s"] >= travelled["pickup_s"]).all()
    assert (travelled["pickup_s"] >= travelled["request_s"]).all()
    # After the day every robotaxi is back in a depot.
    assert (day.taxi_state == int(TaxiState.DEPOT)).all()
    assert sum(len(idle) for idle in day._idle) == 20  # pyright: ignore[reportPrivateUsage]


def test_humans_drive_when_the_eta_exceeds_their_patience() -> None:
    # The arms are 400 m long at 10 m/s, so only a robotaxi already at the
    # origin (a depot) can arrive within 1 s.
    trips = _day(fleet=20, patience_s=1.0).run().trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    too_slow = travelled["quoted_eta_s"] > 1.0
    assert too_slow.sum() > 10
    assert (travelled.loc[too_slow, "mode"] == int(TripMode.CAR)).all()
    assert (travelled.loc[too_slow, "denied"] == 1).all()
    assert (travelled.loc[~too_slow, "mode"] == int(TripMode.ROBOTAXI)).all()
    assert (travelled["arrival_s"] >= 0).all()


def test_humans_drive_at_once_when_no_robotaxi_is_free() -> None:
    # One robotaxi and a request every 50 s on average: it is busy most of
    # the time. Whoever requests while it is busy drives in the same step
    # (author, 2026-11-05), without waiting out their patience.
    day = _day(fleet=1, patience_s=600.0)
    trips = day.run().trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    none_free = travelled["no_robotaxi_free"] == 1
    assert none_free.sum() > 5
    assert (travelled.loc[none_free, "mode"] == int(TripMode.CAR)).all()
    assert (
        travelled.loc[none_free, "car_start_s"] == travelled.loc[none_free, "request_s"]
    ).all()
    assert (travelled.loc[none_free, "robotaxi"] == -1).all()
    assert (travelled["mode"] == int(TripMode.ROBOTAXI)).sum() > 0
    assert (travelled["arrival_s"] >= 0).all()


def test_everyone_drives_without_robotaxis() -> None:
    trips = _day(fleet=20, patience_s=600.0, robotaxis=False).run().trips
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    assert (travelled["mode"] == int(TripMode.CAR)).all()
    assert (travelled["arrival_s"] >= 0).all()


def test_depot_split_follows_early_morning_demand() -> None:
    day = _day(fleet=20, patience_s=600.0)
    # Depot 0 is the centre junction, depot 12 the east arm's far end. Of the
    # four demand points, the east end is nearest depot 12 and the other
    # three nearest the centre: 3/4 and 1/4 of 20.
    assert day.depot_initial.tolist() == [15, 5]
