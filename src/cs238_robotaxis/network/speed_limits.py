"""Speed limits per graph segment, from the SFMTA speed-limit dataset.

Decided (research/simulation/road-network.md): SFMTA limits where a segment
matches, 25 mph elsewhere. SFMTA segments are keyed by the city's street
identifier, not OSM ids, so they are matched by geometry: an SFMTA line
within a set distance of the OSM segment's midpoint, and close to parallel.
Rows whose limit means "not posted" (see `NetworkBuildConfig`) count as
matched but take the default.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from cs238_robotaxis.geo import bearing_deg, lonlat_to_xy


@dataclass(frozen=True)
class SpeedLimitMatch:
    """Result for one segment: limit used (mph) and how it was decided."""

    limit_mph: float
    source: str  # "sfmta", "sfmta_not_posted", or "default"


def load_sfmta_lines(path: Path) -> tuple[list[Any], list[int]]:
    """SFMTA segments as shapely lines in local metres, with their limits (mph)."""
    from shapely.geometry import LineString

    lines: list[Any] = []
    limits: list[int] = []
    for row in json.loads(path.read_text()):
        shape = row.get("shape")
        if not shape or row.get("speedlimit") is None:
            continue
        for part in shape["coordinates"]:
            coords = np.asarray(part, dtype=np.float64)
            if len(coords) < 2:
                continue
            x, y = lonlat_to_xy(coords[:, 0], coords[:, 1])
            lines.append(LineString(np.stack([x, y], axis=1)))
            limits.append(int(float(row["speedlimit"])))
    return lines, limits


class SpeedLimitMatcher:
    """Finds the SFMTA limit for a segment given its polyline in metres."""

    def __init__(
        self,
        lines: list[Any],
        limits: list[int],
        max_distance_m: float,
        max_angle_deg: float,
        no_limit_values: tuple[int, ...],
        default_mph: float,
    ) -> None:
        """Index the SFMTA lines for nearest-line queries."""
        from shapely import STRtree

        self._lines = lines
        self._limits = limits
        self._tree = STRtree(lines)
        self._max_distance_m = max_distance_m
        self._max_angle_deg = max_angle_deg
        self._no_limit_values = set(no_limit_values)
        self._default_mph = default_mph

    def match(self, polyline: np.ndarray) -> SpeedLimitMatch:
        """Speed limit for one segment, polyline (points, 2) in metres."""
        from shapely.geometry import LineString, Point

        segment = LineString(polyline)
        mid = segment.interpolate(0.5, normalized=True)
        direction = _local_bearing(segment, segment.project(mid))
        best: tuple[float, int] | None = None
        candidates = self._tree.query(mid.buffer(self._max_distance_m))
        for index in candidates:
            line = self._lines[int(index)]
            distance = float(line.distance(mid))
            if distance > self._max_distance_m:
                continue
            along = line.project(Point(mid.x, mid.y))
            if (
                _axis_angle(direction, _local_bearing(line, along))
                > self._max_angle_deg
            ):
                continue
            if best is None or distance < best[0]:
                best = (distance, int(index))
        if best is None:
            return SpeedLimitMatch(self._default_mph, "default")
        limit = self._limits[best[1]]
        if limit in self._no_limit_values:
            return SpeedLimitMatch(self._default_mph, "sfmta_not_posted")
        return SpeedLimitMatch(float(limit), "sfmta")


def _local_bearing(line: Any, along: float, half_window_m: float = 5.0) -> float:
    a = line.interpolate(max(0.0, along - half_window_m))
    b = line.interpolate(min(line.length, along + half_window_m))
    return bearing_deg(b.x - a.x, b.y - a.y)


def _axis_angle(bearing_a: float, bearing_b: float) -> float:
    """Angle between two lines regardless of direction, in [0, 90] degrees."""
    diff = abs(bearing_a - bearing_b) % 180.0
    return min(diff, 180.0 - diff) if not math.isnan(diff) else 90.0
