"""Turn the annotated graph into a `RoadNetwork` of arrays.

The graph arrives with tunnels added (tunnels.py) and, on every surface
segment, `lanes_per_direction`, `speed_mph` and `speed_source` set
(build.py). Junction and segment order is fixed here, so the same graph
always gives the same indices: surface junctions sorted by OSM id, then
tunnel junctions by id; segments sorted by (from, to, key).
"""

from __future__ import annotations

from typing import Any

import networkx as nx
import numpy as np

from cs238_robotaxis.geo import heading_change_deg, lonlat_to_xy
from cs238_robotaxis.network.geometry import end_bearings, segment_polyline
from cs238_robotaxis.network.road_network import (
    JunctionKind,
    RoadNetwork,
    SegmentKind,
    SpeedLimitSource,
    Turn,
)
from cs238_robotaxis.units import METRES_PER_MILE, SECONDS_PER_HOUR

MPS_PER_MPH = METRES_PER_MILE / SECONDS_PER_HOUR

_SPEED_SOURCE = {
    "default": SpeedLimitSource.DEFAULT,
    "sfmta": SpeedLimitSource.SFMTA,
    "sfmta_not_posted": SpeedLimitSource.SFMTA_NOT_POSTED,
    "tunnel_or_ramp": SpeedLimitSource.TUNNEL_OR_RAMP,
}
_SEGMENT_KIND = {
    "surface": SegmentKind.SURFACE,
    "tunnel": SegmentKind.TUNNEL,
    "ramp": SegmentKind.RAMP,
}


def classify_turn(
    heading_change: float,
    returns_to_start: bool,
    straight_max_deg: float,
    u_turn_min_deg: float,
) -> Turn:
    """Turn class from the signed heading change (positive = right)."""
    if returns_to_start or abs(heading_change) >= u_turn_min_deg:
        return Turn.U_TURN
    if abs(heading_change) <= straight_max_deg:
        return Turn.STRAIGHT
    return Turn.RIGHT if heading_change > 0 else Turn.LEFT


def assemble(
    graph: nx.MultiDiGraph[Any],
    junction_signal_by_node: dict[Any, int],
    signal_lon: np.ndarray,
    signal_lat: np.ndarray,
    signal_names: tuple[str, ...],
    signal_ids: tuple[str, ...],
    portal_nodes: list[Any],
    portal_names: tuple[str, ...],
    tunnel_nodes: dict[str, list[int]],
    depot_nodes: list[Any],
    depot_names: tuple[str, ...],
    tunnel_min_headway_s: float,
    straight_max_deg: float,
    u_turn_min_deg: float,
) -> RoadNetwork:
    """Build the arrays. See the module docstring for the ordering rules."""
    surface = sorted(n for n, d in graph.nodes(data=True) if d.get("kind") != "tunnel")
    tunnel = sorted(
        (n for n, d in graph.nodes(data=True) if d.get("kind") == "tunnel"),
        reverse=True,
    )
    nodes = [*surface, *tunnel]
    index = {node: i for i, node in enumerate(nodes)}

    lon = np.array([graph.nodes[n]["x"] for n in nodes], dtype=np.float64)
    lat = np.array([graph.nodes[n]["y"] for n in nodes], dtype=np.float64)
    x, y = lonlat_to_xy(lon, lat)

    edges = sorted(
        graph.edges(keys=True, data=True),
        key=lambda e: (index[e[0]], index[e[1]], e[2]),
    )
    count = len(edges)
    seg_from = np.empty(count, dtype=np.int64)
    seg_to = np.empty(count, dtype=np.int64)
    length = np.empty(count, dtype=np.float64)
    speed = np.empty(count, dtype=np.float64)
    speed_source = np.empty(count, dtype=np.int64)
    lanes = np.empty(count, dtype=np.int64)
    kind = np.empty(count, dtype=np.int64)
    oneway = np.empty(count, dtype=bool)
    osm_way = np.empty(count, dtype=np.int64)
    start_bearing = np.empty(count, dtype=np.float64)
    end_bearing = np.empty(count, dtype=np.float64)
    names: list[str] = []
    for i, (u, v, _key, data) in enumerate(edges):
        seg_from[i], seg_to[i] = index[u], index[v]
        length[i] = float(data["length"])
        speed[i] = float(data["speed_mph"]) * MPS_PER_MPH
        speed_source[i] = _SPEED_SOURCE[data.get("speed_source", "tunnel_or_ramp")]
        lanes[i] = int(data["lanes_per_direction"])
        kind[i] = _SEGMENT_KIND[data.get("kind", "surface")]
        oneway[i] = all(str(f) == "True" for f in _as_list(data.get("oneway")))
        osmid = _as_list(data.get("osmid"))
        osm_way[i] = int(osmid[0]) if osmid and osmid[0] is not None else -1
        if "start_bearing_deg" in data:  # kept from before junctions were merged
            start_bearing[i] = float(data["start_bearing_deg"])
            end_bearing[i] = float(data["end_bearing_deg"])
        else:
            start_bearing[i], end_bearing[i] = end_bearings(
                segment_polyline(graph, u, v, data)
            )
        names.append(" / ".join(str(n) for n in _as_list(data.get("name")) if n) or "")

    _give_ramps_their_tunnels_direction(
        seg_from, seg_to, kind, start_bearing, end_bearing
    )

    # Movements: every pair (in-segment, out-segment) meeting at a junction.
    outgoing: list[list[int]] = [[] for _ in nodes]
    for s in range(count):
        outgoing[int(seg_from[s])].append(s)
    move_from: list[int] = []
    move_to: list[int] = []
    move_turn: list[int] = []
    for s in range(count):
        for t in outgoing[int(seg_to[s])]:
            change = heading_change_deg(float(end_bearing[s]), float(start_bearing[t]))
            returns_to_start = bool(seg_to[t] == seg_from[s])
            turn = classify_turn(
                change, returns_to_start, straight_max_deg, u_turn_min_deg
            )
            move_from.append(s)
            move_to.append(t)
            move_turn.append(int(turn))

    junction_signal = np.array(
        [junction_signal_by_node.get(n, -1) for n in nodes], dtype=np.int64
    )
    junction_kind = np.array(
        [
            JunctionKind.TUNNEL if n in set(tunnel) else JunctionKind.SURFACE
            for n in nodes
        ],
        dtype=np.int64,
    )
    return RoadNetwork(
        junction_lon=lon,
        junction_lat=lat,
        junction_x_m=x,
        junction_y_m=y,
        junction_osm_id=np.array(nodes, dtype=np.int64),
        junction_kind=junction_kind,
        junction_signal=junction_signal,
        # Placeholders until control.apply_stop_control: signals only.
        junction_control=np.where(junction_signal >= 0, 1, 0).astype(np.int64),
        segment_from=seg_from,
        segment_to=seg_to,
        segment_length_m=length,
        segment_speed_limit_mps=speed,
        segment_speed_limit_source=speed_source,
        segment_lanes=lanes,
        segment_kind=kind,
        segment_robotaxi_only=kind != SegmentKind.SURFACE,
        segment_oneway=oneway,
        segment_osm_way_id=osm_way,
        segment_start_bearing_deg=start_bearing,
        segment_end_bearing_deg=end_bearing,
        segment_stop=np.zeros(count, dtype=bool),
        movement_from_segment=np.array(move_from, dtype=np.int64),
        movement_to_segment=np.array(move_to, dtype=np.int64),
        movement_turn=np.array(move_turn, dtype=np.int64),
        signal_lon=signal_lon,
        signal_lat=signal_lat,
        portal_junction=np.array([index[n] for n in portal_nodes], dtype=np.int64),
        tunnel_inbound_junctions=np.array(
            [index[n] for n in tunnel_nodes["inbound"]], dtype=np.int64
        ),
        tunnel_outbound_junctions=np.array(
            [index[n] for n in tunnel_nodes["outbound"]], dtype=np.int64
        ),
        depot_junction=np.array([index[n] for n in depot_nodes], dtype=np.int64),
        tunnel_min_headway_s=tunnel_min_headway_s,
        segment_name=tuple(names),
        signal_name=signal_names,
        signal_sfmta_object_id=signal_ids,
        portal_name=portal_names,
        depot_name=depot_names,
    )


def _give_ramps_their_tunnels_direction(
    seg_from: np.ndarray,
    seg_to: np.ndarray,
    kind: np.ndarray,
    start_bearing: np.ndarray,
    end_bearing: np.ndarray,
) -> None:
    """Set each ramp's heading to that of the tunnel it serves, in place.

    A ramp joins a portal junction to a tunnel junction placed at the same
    point, so its own geometry has no direction (it would read as due
    north). Turns onto and off ramps are classified from these headings, and
    signal phases group approaches by them, so a ramp takes the heading of
    its tunnel: the tunnel segment leaving its tunnel junction (entry ramps)
    or arriving at it (exit ramps), whichever exists.
    """
    tunnel = np.flatnonzero(kind == SegmentKind.TUNNEL)
    heading_at: dict[int, float] = {}
    for s in tunnel:  # arriving first, then leaving overrides: leaving wins
        heading_at[int(seg_to[s])] = float(end_bearing[s])
    for s in tunnel:
        heading_at[int(seg_from[s])] = float(start_bearing[s])
    for s in np.flatnonzero(kind == SegmentKind.RAMP):
        node = int(seg_to[s]) if int(seg_to[s]) in heading_at else int(seg_from[s])
        if node in heading_at:
            start_bearing[s] = end_bearing[s] = heading_at[node]


def _as_list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else [value]  # pyright: ignore[reportUnknownArgumentType]
