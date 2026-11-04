import numpy as np

from cs238_robotaxis.network.speed_limits import SpeedLimitMatcher


def _matcher() -> SpeedLimitMatcher:
    from shapely.geometry import LineString

    lines = [
        LineString([(0, 0), (200, 0)]),  # east-west street, 30 mph
        LineString([(0, 300), (200, 300)]),  # east-west street, not posted
    ]
    return SpeedLimitMatcher(
        lines,
        [30, 0],
        max_distance_m=15.0,
        max_angle_deg=30.0,
        no_limit_values=(0, 99),
        default_mph=25.0,
    )


def test_parallel_segment_on_the_line_takes_its_limit() -> None:
    match = _matcher().match(np.array([[20.0, 5.0], [120.0, 5.0]]))
    assert (match.limit_mph, match.source) == (30.0, "sfmta")


def test_crossing_street_does_not_take_the_limit_of_the_street_it_crosses() -> None:
    # A north-south segment whose midpoint is on the 30 mph line.
    match = _matcher().match(np.array([[100.0, -50.0], [100.0, 50.0]]))
    assert (match.limit_mph, match.source) == (25.0, "default")


def test_not_posted_limit_falls_back_to_the_default() -> None:
    match = _matcher().match(np.array([[20.0, 300.0], [120.0, 300.0]]))
    assert (match.limit_mph, match.source) == (25.0, "sfmta_not_posted")


def test_far_segment_is_unmatched() -> None:
    match = _matcher().match(np.array([[20.0, 100.0], [120.0, 100.0]]))
    assert match.source == "default"
