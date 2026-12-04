"""Add the robotaxi-only tunnels and their portal ramps to the graph.

Decided (research/scenario-and-data/tunnel-layout.md, decisions 1-8): twin
one-way tunnels, one lane each, along Geary Blvd and 19th Ave, as ordinary
robotaxi-only segments with no signals, entered and left by ramps taken as
turns at six portal junctions.

Layout built here, for portals P0..P5 in corridor order (P0 = 19th Ave at
Holloway, P5 = Geary at Kearny):
- each tunnel has one tunnel junction per portal; tunnel "inbound" runs
  P0 -> P5 (towards downtown), "outbound" P5 -> P0;
- a tunnel segment joins consecutive tunnel junctions. Its length is the
  straight-line distance between the two portal junctions: the corridor is
  nearly straight between portals, so this slightly underestimates it;
- at every portal except a tunnel's last, an entry ramp runs from the surface
  junction down to the tunnel junction; at every portal except a tunnel's
  first, an exit ramp runs back up. Ramp length and speed are placeholders
  (open question in tunnel-layout.md).

With `loop=True` (the loop experiment, author 2026-12-04) the portals are
in loop order, the last tunnel junction of each direction joins the first,
and every portal has both an entry and an exit ramp: no portal is an end
that every vehicle must leave by (tunnel-layout.md, possible follow-up).

Tunnel junctions get new negative node ids, so they can never collide with
OSM node ids.
"""

from __future__ import annotations

import math
from typing import Any

import networkx as nx

from cs238_robotaxis.geo import lonlat_to_xy

TUNNEL_DIRECTIONS = ("inbound", "outbound")


def add_tunnels(
    graph: nx.MultiDiGraph[Any],
    portal_nodes: list[Any],
    tunnel_speed_mph: float,
    ramp_length_m: float,
    ramp_speed_mph: float,
    loop: bool = False,
) -> dict[str, list[int]]:
    """Add tunnel junctions, tunnel segments and ramps to `graph` in place.

    Args:
        graph: the surface graph (OSMnx attributes, lon/lat in `x`, `y`).
        portal_nodes: surface junction of each portal, in corridor order.
        tunnel_speed_mph: tunnel speed limit.
        ramp_length_m: length of every ramp.
        ramp_speed_mph: ramp speed limit.
        loop: close each direction into a loop, with ramps at every portal.

    Returns:
        Tunnel junction ids per direction, in that direction's travel order.
    """
    tunnel_nodes: dict[str, list[int]] = {}
    next_id = -1
    for direction in TUNNEL_DIRECTIONS:
        order = portal_nodes if direction == "inbound" else portal_nodes[::-1]
        ids: list[int] = []
        for portal in order:
            graph.add_node(
                next_id,
                x=graph.nodes[portal]["x"],
                y=graph.nodes[portal]["y"],
                kind="tunnel",
                tunnel=direction,
                portal=portal,
            )
            ids.append(next_id)
            next_id -= 1
        tunnel_nodes[direction] = ids

        for i, node in enumerate(ids):
            portal = order[i]
            last = i + 1 == len(ids)
            if not last or loop:
                following = (i + 1) % len(ids)
                graph.add_edge(
                    node,
                    ids[following],
                    kind="tunnel",
                    length=_distance_m(graph, portal, order[following]),
                    speed_mph=tunnel_speed_mph,
                    lanes_per_direction=1,
                    name=f"tunnel {direction}",
                    oneway=True,
                )
                graph.add_edge(
                    portal,
                    node,
                    kind="ramp",
                    length=ramp_length_m,
                    speed_mph=ramp_speed_mph,
                    lanes_per_direction=1,
                    name=f"entry ramp {direction}",
                    oneway=True,
                )
            if i > 0 or loop:
                graph.add_edge(
                    node,
                    portal,
                    kind="ramp",
                    length=ramp_length_m,
                    speed_mph=ramp_speed_mph,
                    lanes_per_direction=1,
                    name=f"exit ramp {direction}",
                    oneway=True,
                )
    return tunnel_nodes


def _distance_m(graph: nx.MultiDiGraph[Any], a: Any, b: Any) -> float:
    import numpy as np

    x, y = lonlat_to_xy(
        np.array([graph.nodes[a]["x"], graph.nodes[b]["x"]], dtype=np.float64),
        np.array([graph.nodes[a]["y"], graph.nodes[b]["y"]], dtype=np.float64),
    )
    return math.hypot(float(x[1] - x[0]), float(y[1] - y[0]))
