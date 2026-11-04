import numpy as np

from cs238_robotaxis.network.control import apply_stop_control
from cs238_robotaxis.network.road_network import JunctionControl, RoadNetwork
from cs238_robotaxis.network.stop_signs import StopSign, match_stop_signs

from .test_assemble import toy_network


def _index(network: RoadNetwork) -> dict[int, int]:
    return {int(osm): i for i, osm in enumerate(network.junction_osm_id)}


def _segment(network: RoadNetwork, a: int, b: int) -> int:
    index = _index(network)
    pairs = list(
        zip(network.segment_from.tolist(), network.segment_to.tolist(), strict=True)
    )
    return pairs.index((index[a], index[b]))


def _sign_at(network: RoadNetwork, osm_node: int, facing: str | None) -> StopSign:
    j = _index(network)[osm_node]
    return StopSign(
        "1", float(network.junction_lon[j]), float(network.junction_lat[j]), facing, ""
    )


def _match(
    network: RoadNetwork, signs: list[StopSign]
) -> tuple[np.ndarray, list[tuple[StopSign, str]]]:
    return match_stop_signs(
        signs,
        np.stack([network.junction_x_m, network.junction_y_m], axis=1),
        network.junction_kind == 0,
        network.segment_to,
        network.segment_end_bearing_deg,
        network.segment_kind == 0,
        radius_m=30.0,
        max_angle_deg=45.0,
    )


def test_sign_stops_the_approach_travelling_in_its_direction() -> None:
    network = toy_network(with_tunnel=False)
    # At junction 1 (north-west corner), a northbound sign stops traffic
    # arriving north on 1st Avenue (4 -> 1), not westbound A Street (2 -> 1).
    stopped, unmatched = _match(network, [_sign_at(network, 1, "NB")])
    assert not unmatched
    assert stopped[_segment(network, 4, 1)]
    assert not stopped[_segment(network, 2, 1)]


def test_signs_without_direction_or_approach_are_reported() -> None:
    network = toy_network(with_tunnel=False)
    # Nothing arrives at junction 1 travelling south.
    signs = [_sign_at(network, 1, None), _sign_at(network, 1, "SB")]
    stopped, unmatched = _match(network, signs)
    assert not stopped.any()
    assert sorted(reason for _, reason in unmatched) == [
        "no approach in reach",
        "no direction",
    ]


def test_all_way_two_way_and_signal_precedence() -> None:
    network = toy_network(with_tunnel=False)
    index = _index(network)
    # Junction 1: both approaches stopped -> all-way stop.
    # Junction 3: only 3rd Avenue northbound stopped -> two-way stop.
    # Junction 5 is signalled in the toy network: its sign is ignored.
    signs = [
        _sign_at(network, 1, "NB"),
        _sign_at(network, 1, "WB"),
        _sign_at(network, 3, "NB"),
        _sign_at(network, 5, "EB"),
    ]
    stopped, _ = _match(network, signs)
    updated, report = apply_stop_control(network, stopped)
    assert updated.junction_control[index[1]] == JunctionControl.ALL_WAY_STOP
    assert updated.junction_control[index[3]] == JunctionControl.TWO_WAY_STOP
    assert updated.junction_control[index[5]] == JunctionControl.SIGNAL
    assert updated.junction_control[index[6]] == JunctionControl.UNCONTROLLED
    assert not updated.segment_stop[_segment(network, 4, 5)]
    assert report["signs_ignored_at_signalled_junctions"] == 1


def test_exit_ramps_stop_at_unsignalled_portals() -> None:
    network = toy_network(with_tunnel=True)
    updated, _ = apply_stop_control(network, np.zeros(network.num_segments, dtype=bool))
    index = _index(network)
    ramps_in = (network.segment_kind == 2) & (
        network.junction_kind[network.segment_to] == 0
    )
    assert updated.segment_stop[ramps_in].all()
    # Portals 4 and 6 have no signal and no signs: the exit ramp is the only
    # stopped approach, so each is a two-way stop.
    assert updated.junction_control[index[4]] == JunctionControl.TWO_WAY_STOP
    assert updated.junction_control[index[6]] == JunctionControl.TWO_WAY_STOP
