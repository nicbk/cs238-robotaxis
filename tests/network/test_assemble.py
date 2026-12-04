from pathlib import Path

import numpy as np
import pytest

from cs238_robotaxis.geo import heading_change_deg
from cs238_robotaxis.network.assemble import assemble, classify_turn
from cs238_robotaxis.network.road_network import RoadNetwork, SegmentKind, Turn, count
from cs238_robotaxis.network.tunnels import add_tunnels

from .toy import toy_graph


@pytest.mark.parametrize(
    ("bearing_in", "bearing_out", "expected"),
    [
        (0.0, 0.0, 0.0),
        (0.0, 90.0, 90.0),
        (0.0, 270.0, -90.0),
        (350.0, 10.0, 20.0),
        (10.0, 350.0, -20.0),
        (0.0, 180.0, 180.0),
    ],
)
def test_heading_change_is_signed_and_wrapped(
    bearing_in: float, bearing_out: float, expected: float
) -> None:
    assert heading_change_deg(bearing_in, bearing_out) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("change", "returns", "expected"),
    [
        (0.0, False, Turn.STRAIGHT),
        (25.0, False, Turn.STRAIGHT),
        (90.0, False, Turn.RIGHT),
        (-90.0, False, Turn.LEFT),
        (170.0, False, Turn.U_TURN),
        (0.0, True, Turn.U_TURN),
    ],
)
def test_classify_turn(change: float, returns: bool, expected: Turn) -> None:
    assert (
        classify_turn(change, returns, straight_max_deg=30.0, u_turn_min_deg=150.0)
        == expected
    )


def toy_network(with_tunnel: bool) -> RoadNetwork:
    graph = toy_graph()
    portals = [4, 6]
    tunnel_nodes: dict[str, list[int]] = {"inbound": [], "outbound": []}
    if with_tunnel:
        tunnel_nodes = add_tunnels(
            graph, portals, 35.0, ramp_length_m=50.0, ramp_speed_mph=25.0
        )
    return assemble(
        graph,
        junction_signal_by_node={5: 0, 2: 0},
        signal_lon=np.array([0.0]),
        signal_lat=np.array([0.0]),
        signal_names=("2nd & B",),
        signal_ids=("1",),
        portal_nodes=portals if with_tunnel else [],
        portal_names=("west", "east") if with_tunnel else (),
        tunnel_nodes=tunnel_nodes,
        depot_nodes=[1],
        depot_names=("depot",),
        tunnel_min_headway_s=1.0,
        straight_max_deg=30.0,
        u_turn_min_deg=150.0,
    )


def test_one_way_street_has_no_segment_against_its_direction() -> None:
    network = toy_network(with_tunnel=False)
    index = {int(osm): i for i, osm in enumerate(network.junction_osm_id)}
    pairs = set(
        zip(network.segment_from.tolist(), network.segment_to.tolist(), strict=True)
    )
    assert (index[5], index[2]) in pairs  # 2nd Avenue northbound exists
    assert (index[2], index[5]) not in pairs  # and southbound does not


def test_movements_join_consecutive_segments_with_correct_turns() -> None:
    network = toy_network(with_tunnel=False)
    index = {int(osm): i for i, osm in enumerate(network.junction_osm_id)}
    seg = {
        (int(f), int(t)): s
        for s, (f, t) in enumerate(
            zip(network.segment_from, network.segment_to, strict=True)
        )
    }
    moves = {
        (int(a), int(b)): Turn(int(turn))
        for a, b, turn in zip(
            network.movement_from_segment,
            network.movement_to_segment,
            network.movement_turn,
            strict=True,
        )
    }
    east_on_b = seg[(index[4], index[5])]
    # Heading east on B St at 2nd Ave: north up 2nd Ave is a left turn,
    # continuing east is straight, and turning back west is a U-turn.
    assert moves[(east_on_b, seg[(index[5], index[2])])] == Turn.LEFT
    assert moves[(east_on_b, seg[(index[5], index[6])])] == Turn.STRAIGHT
    assert moves[(east_on_b, seg[(index[5], index[4])])] == Turn.U_TURN
    # Every movement joins a segment to one that starts where it ends.
    to_of_from = network.segment_to[network.movement_from_segment]
    from_of_to = network.segment_from[network.movement_to_segment]
    assert np.array_equal(to_of_from, from_of_to)


def test_tunnel_layout_ramps_and_robotaxi_only_flags() -> None:
    network = toy_network(with_tunnel=True)
    kind = network.segment_kind
    # Two portals: one tunnel segment per direction, one entry and one exit
    # ramp per direction (no entry at a tunnel's last portal, no exit at its
    # first).
    assert count(kind == int(SegmentKind.TUNNEL)) == 2
    assert count(kind == int(SegmentKind.RAMP)) == 4
    assert np.array_equal(network.segment_robotaxi_only, kind != SegmentKind.SURFACE)
    tunnel = kind == SegmentKind.TUNNEL
    np.testing.assert_allclose(network.segment_speed_limit_mps[tunnel], 35 * 0.44704)
    # Portals 4 and 6 are 200 m apart; the tunnel segment takes that length.
    np.testing.assert_allclose(network.segment_length_m[tunnel], 200.0, rtol=1e-3)
    # No signal inside a tunnel.
    tunnel_junctions = np.concatenate(
        [network.tunnel_inbound_junctions, network.tunnel_outbound_junctions]
    )
    assert np.all(network.junction_signal[tunnel_junctions] == -1)


def test_signal_groups_are_carried_into_the_arrays() -> None:
    network = toy_network(with_tunnel=False)
    index = {int(osm): i for i, osm in enumerate(network.junction_osm_id)}
    assert network.junction_signal[index[5]] == 0
    assert network.junction_signal[index[2]] == 0
    assert network.junction_signal[index[1]] == -1


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    network = toy_network(with_tunnel=True)
    network.save(tmp_path)
    loaded = RoadNetwork.load(tmp_path)
    assert loaded.summary() == network.summary()
    np.testing.assert_array_equal(loaded.movement_turn, network.movement_turn)
    assert loaded.segment_name == network.segment_name
    assert loaded.tunnel_min_headway_s == network.tunnel_min_headway_s


@pytest.mark.parametrize("loop", [False, True])
def test_tunnel_line_has_end_portals_and_loop_has_none(loop: bool) -> None:
    # Line: each direction has one segment fewer than portals, no entry ramp
    # at its last portal and no exit ramp at its first (vehicles must leave
    # at the end). Loop: the last tunnel junction joins the first, and every
    # portal has an entry and an exit ramp in each direction.
    graph = toy_graph()
    portals = [4, 6, 1]
    nodes = add_tunnels(
        graph, portals, 35.0, ramp_length_m=50.0, ramp_speed_mph=25.0, loop=loop
    )
    for ids in nodes.values():
        tunnel = [
            (u, v) for u, v, k in graph.edges(data="kind") if k == "tunnel" and u in ids
        ]
        assert len(tunnel) == (3 if loop else 2)
        assert ((ids[-1], ids[0]) in tunnel) == loop
        entries = [
            v for u, v, k in graph.edges(data="kind") if k == "ramp" and v in ids
        ]
        exits = [u for u, v, k in graph.edges(data="kind") if k == "ramp" and u in ids]
        assert len(entries) == (3 if loop else 2)
        assert len(exits) == (3 if loop else 2)
        assert (ids[-1] in entries) == loop
        assert (ids[0] in exits) == loop
