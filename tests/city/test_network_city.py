"""Checks of the full San Francisco network (city tier: `pytest -m city`).

The first run builds the network (about 80 s, 1 GB); later runs use the cache.
"""

from __future__ import annotations

import itertools
import time
import xml.etree.ElementTree as ET
from typing import Any

import numpy as np
import pytest

from cs238_robotaxis.network import build, osm_graph, sources
from cs238_robotaxis.network.config import DEFAULT
from cs238_robotaxis.network.road_network import (
    JunctionControl,
    RoadNetwork,
    SegmentKind,
    count,
)

pytestmark = pytest.mark.city


@pytest.fixture(scope="module")
def network() -> RoadNetwork:
    return build.load_or_build(DEFAULT)[0]


def _graph(highway_types: tuple[str, ...]) -> Any:
    return osm_graph.cached_drive_graph(
        sources.fetch(sources.OSM_EXTRACT),
        sources.OSM_EXTRACT.sha256,
        sources.fetch(sources.CITY_BOUNDARY),
        sources.CITY_BOUNDARY.sha256,
        highway_types,
        build.WORK_DIR,
    )


def test_counts_with_freeways_match_the_2026_11_03_measurement() -> None:
    graph = _graph((*DEFAULT.drive_highway_types, "motorway", "motorway_link"))
    assert (graph.number_of_nodes(), graph.number_of_edges()) == (10_048, 27_749)


def test_counts_without_freeways(network: RoadNetwork) -> None:
    graph = _graph(DEFAULT.drive_highway_types)
    assert (graph.number_of_nodes(), graph.number_of_edges()) == (9_754, 27_144)
    # After merging junctions closer than 30 m (network/consolidate.py).
    summary = network.summary()
    assert (summary["junctions_surface"], summary["segments_surface"]) == (
        7_769,
        23_679,
    )


def test_merging_left_no_short_inner_segments(network: RoadNetwork) -> None:
    """Divided intersections are one junction: no inner segment under 30 m.

    Segments with both ends at one signal are the inner segments of a divided
    intersection; before merging there were 1,269 (median 13 m), whose loops
    locked (research/simulation/queue-simulator.md, gridlock diagnosis).
    """
    signal = network.junction_signal
    inner = (signal[network.segment_from] >= 0) & (
        signal[network.segment_from] == signal[network.segment_to]
    )
    surface = network.segment_kind == int(SegmentKind.SURFACE)
    short = network.segment_length_m < DEFAULT.junction_merge_distance_m
    assert int((inner & surface & short).sum()) == 0


def test_no_segment_runs_against_a_one_way_direction() -> None:
    """Every stretch between consecutive OSM nodes, against its way's direction.

    A segment of the simplified graph follows a chain of OSM nodes (its
    geometry). For each consecutive pair (a, b) on a one-way way, only a -> b
    (or b -> a for `oneway=-1`) is legal.
    """
    xml_path = osm_graph.filtered_xml_path(build.WORK_DIR, DEFAULT.drive_highway_types)
    graph = _graph(DEFAULT.drive_highway_types)
    node_at: dict[tuple[float, float], str] = {}
    legal: set[tuple[str, str]] = set()
    for _, element in ET.iterparse(xml_path):
        if element.tag == "node":
            key = (
                round(float(element.attrib["lon"]), 7),
                round(float(element.attrib["lat"]), 7),
            )
            node_at[key] = element.attrib["id"]
        elif element.tag == "way":
            tags = {t.attrib["k"]: t.attrib["v"] for t in element.iter("tag")}
            refs = [nd.attrib["ref"] for nd in element.iter("nd")]
            if tags.get("oneway") in ("yes", "true", "1"):
                legal.update(itertools.pairwise(refs))
            elif tags.get("oneway") == "-1":
                legal.update((b, a) for a, b in itertools.pairwise(refs))
            element.clear()
    forbidden = {(b, a) for a, b in legal} - legal
    violations: list[tuple[Any, str, str]] = []
    checked = 0
    for u, v, data in graph.edges(data=True):
        if data.get("geometry") is not None:
            chain = [
                node_at.get((round(x, 7), round(y, 7)))
                for x, y in data["geometry"].coords
            ]
        else:
            chain = [str(u), str(v)]
        for a, b in itertools.pairwise(chain):
            checked += 1
            if a is not None and b is not None and (a, b) in forbidden:
                violations.append((data.get("name"), a, b))
    assert checked > 27_000
    assert violations == []


def test_tunnels_are_robotaxi_only_at_the_decided_speed(network: RoadNetwork) -> None:
    kind = network.segment_kind
    tunnel_or_ramp = kind != int(SegmentKind.SURFACE)
    assert np.array_equal(network.segment_robotaxi_only, tunnel_or_ramp)
    tunnel = kind == int(SegmentKind.TUNNEL)
    np.testing.assert_allclose(network.segment_speed_limit_mps[tunnel], 35 * 0.44704)
    assert network.tunnel_min_headway_s == 1.0
    miles_per_direction = network.segment_length_m[tunnel].sum() / 2 / 1609.344
    assert 7.0 < miles_per_direction < 9.0  # SFCTA: about 10 miles incl. Daly City
    assert count(tunnel) == 10
    assert count(kind == int(SegmentKind.RAMP)) == 20


def test_portals_and_their_control(network: RoadNetwork) -> None:
    assert network.portal_name[0].startswith("19th Ave at Holloway")
    control = network.junction_control[network.portal_junction]
    # Five portals are signalled; Geary at Kearny is a two-way stop, its exit
    # ramps stopping (research/scenario-and-data/stop-control.md, proposal 4).
    assert control.tolist() == [JunctionControl.SIGNAL] * 5 + [
        JunctionControl.TWO_WAY_STOP
    ]


def test_signals_and_stop_signs_are_attached(network: RoadNetwork) -> None:
    summary = network.summary()
    assert summary["signals"] >= 1_240  # of 1,305 operating SFMTA signals
    # 3,801 after merging junctions closer than 30 m (4,108 before): fewer
    # junctions, and stop-controlled corners of one intersection merged.
    assert summary["all_way_stop_junctions"] + summary["two_way_stop_junctions"] > 3_700
    # No junction is both signalled and stop-controlled.
    stopped_at = network.segment_to[network.segment_stop]
    assert not np.any(network.junction_signal[stopped_at] >= 0)


def test_second_call_returns_the_cached_network(network: RoadNetwork) -> None:
    started = time.time()
    again, _ = build.load_or_build(DEFAULT)
    assert time.time() - started < 10.0
    assert again.summary() == network.summary()


def test_every_segment_has_a_legal_way_on(network: RoadNetwork) -> None:
    """No vehicle can be stranded: each segment has at least one legal movement.

    Regression: ramps once read as heading due north, so the turn from an
    entry ramp into a southbound tunnel was classed as a U-turn and forbidden,
    leaving robotaxis with no legal move.
    """
    from cs238_robotaxis.simulation.config import SimulationConfig
    from cs238_robotaxis.simulation.network_tensors import NetworkTensors

    net = NetworkTensors.from_network(network, SimulationConfig())
    legal_per_segment = np.bincount(
        net.movement_from[net.movement_legal].numpy(), minlength=net.num_segments
    )
    assert int((legal_per_segment == 0).sum()) == 0
    ramp = net.segment_kind == int(SegmentKind.RAMP)
    tunnel = net.segment_kind == int(SegmentKind.TUNNEL)
    # Every entry ramp's movement into its tunnel is legal.
    ramp_into_tunnel = ramp[net.movement_from] & tunnel[net.movement_to]
    assert int(ramp_into_tunnel.sum()) == 10
    assert bool(net.movement_legal[ramp_into_tunnel].all())
