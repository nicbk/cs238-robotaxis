"""Segment polylines and bearings, in local metres (see cs238_robotaxis.geo)."""

from __future__ import annotations

from typing import Any

import networkx as nx
import numpy as np
from jaxtyping import Float

from cs238_robotaxis.geo import bearing_deg, lonlat_to_xy


def segment_polyline(
    graph: nx.MultiDiGraph[Any], u: Any, v: Any, data: dict[str, Any]
) -> Float[np.ndarray, "points 2"]:
    """The segment's shape from u to v as (x, y) metres, at least two points.

    OSMnx stores the shape of curved segments as a lon/lat `geometry`; a
    straight segment has none, and is the line between its two junctions.
    """
    geometry = data.get("geometry")
    if geometry is not None:
        lon, lat = (np.asarray(c, dtype=np.float64) for c in geometry.xy)
    else:
        lon = np.array([graph.nodes[u]["x"], graph.nodes[v]["x"]], dtype=np.float64)
        lat = np.array([graph.nodes[u]["y"], graph.nodes[v]["y"]], dtype=np.float64)
    x, y = lonlat_to_xy(lon, lat)
    return np.stack([x, y], axis=1)


def end_bearings(polyline: Float[np.ndarray, "points 2"]) -> tuple[float, float]:
    """Compass bearing of travel at the segment's start and at its end."""
    start = polyline[1] - polyline[0]
    end = polyline[-1] - polyline[-2]
    return bearing_deg(float(start[0]), float(start[1])), bearing_deg(
        float(end[0]), float(end[1])
    )
