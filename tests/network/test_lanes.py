import pytest

from cs238_robotaxis.network.lanes import lanes_per_direction, parse_lane_counts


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
