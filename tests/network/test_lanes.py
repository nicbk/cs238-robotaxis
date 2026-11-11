from __future__ import annotations

from typing import Any

import networkx as nx
import pytest

from cs238_robotaxis.network.lanes import (
    assign_lanes,
    lanes_per_direction,
    parse_lane_counts,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, []),
        ("2", [2]),
        ("2;3", [2, 3]),
        (["1", "2"], [1, 2]),
        ("0", []),
        ("x", []),
    ],
)
def test_parse_lane_counts(value: object, expected: list[int]) -> None:
    assert parse_lane_counts(value) == expected


def test_untagged_two_way_street_has_the_default() -> None:
    assert lanes_per_direction({"oneway": False, "reversed": False}, default=1) == 1


def test_one_way_street_has_all_its_lanes() -> None:
    assert lanes_per_direction({"oneway": True, "lanes": "3"}, default=1) == 3


def test_two_way_street_splits_total_lanes() -> None:
    edge = {"oneway": False, "reversed": False, "lanes": "4"}
    assert lanes_per_direction(edge, default=1) == 2
    # An odd total rounds down, but never below one lane.
    assert lanes_per_direction({**edge, "lanes": "3"}, default=1) == 1
    assert lanes_per_direction({**edge, "lanes": "1"}, default=1) == 1


def test_directional_tags_follow_the_osm_drawing_direction() -> None:
    tags = {"oneway": False, "lanes": "3", "lanes:forward": "2", "lanes:backward": "1"}
    assert lanes_per_direction({**tags, "reversed": False}, default=1) == 2
    assert lanes_per_direction({**tags, "reversed": True}, default=1) == 1


def test_merged_ways_use_the_narrowest_count() -> None:
    assert lanes_per_direction({"oneway": True, "lanes": ["2", "3"]}, default=1) == 2


def _street() -> nx.MultiDiGraph[Any]:
    """Market St, one-way, 0 -> 1 -> 2 -> 3 -> 4, tagged 3 lanes only at 1 -> 2.

    Also a one-way side street "Side" at 2 -> 5 with no tag, and an unnamed
    two-way stretch at 4 -> 6 with no tag.
    """
    g: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    for u, v, tags in (
        (0, 1, {}),
        (1, 2, {"lanes": "3"}),
        (2, 3, {}),
        (3, 4, {}),
    ):
        g.add_edge(u, v, name="Market Street", oneway=True, **tags)
    g.add_edge(2, 5, name="Side Street", oneway=True)
    g.add_edge(4, 6, oneway=False, reversed=False)
    return g


def test_untagged_stretches_take_the_count_of_their_street() -> None:
    g = _street()
    counts = assign_lanes(g, default=1)
    lanes = {(u, v): d["lanes_per_direction"] for u, v, d in g.edges(data=True)}
    sources = {(u, v): d["lanes_source"] for u, v, d in g.edges(data=True)}
    # Every Market stretch takes 3, two steps away included.
    assert [lanes[e] for e in ((0, 1), (1, 2), (2, 3), (3, 4))] == [3, 3, 3, 3]
    assert sources[(1, 2)] == "tag"
    assert sources[(3, 4)] == "street"
    # Another street, and an unnamed stretch, keep the default.
    assert lanes[(2, 5)] == 1
    assert sources[(2, 5)] == "default"
    assert lanes[(4, 6)] == 1
    assert counts == {"tag": 1, "street": 3, "default": 2}


def test_one_way_and_two_way_parts_of_a_street_do_not_share_counts() -> None:
    # A two-way continuation of Market at junction 4, next to tagged one-way
    # stretches: one-way counts are not per direction of a two-way street.
    g = _street()
    g.add_edge(4, 8, name="Market Street", oneway=False, reversed=False)
    assign_lanes(g, default=1)
    assert g.edges[4, 8, 0]["lanes_per_direction"] == 1
    assert g.edges[4, 8, 0]["lanes_source"] == "default"


def test_ties_take_the_smaller_count() -> None:
    g: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    g.add_edge(0, 1, name="A", oneway=True, lanes="2")
    g.add_edge(1, 2, name="A", oneway=True)
    g.add_edge(2, 3, name="A", oneway=True, lanes="4")
    assign_lanes(g, default=1)
    assert g.edges[1, 2, 0]["lanes_per_direction"] == 2
