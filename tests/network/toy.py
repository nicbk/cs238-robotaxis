"""A small hand-built graph in OSMnx's format, for fast network tests.

A 3 x 2 grid of junctions 100 m apart (about 0.0011 degrees of longitude and
0.0009 of latitude near San Francisco), with named streets:

    (1)--A St--(2)--A St--(3)        y = +100 m   ("A Street", two-way)
     |          |          |
    1st        2nd        3rd        ("1st Avenue" etc., two-way;
     |          |          |          "2nd Avenue" one-way northbound)
    (4)--B St--(5)--B St--(6)        y = 0 m      ("B Street", two-way)
"""

from __future__ import annotations

from typing import Any

import networkx as nx

from cs238_robotaxis.geo import (
    METRES_PER_DEGREE_LAT,
    METRES_PER_DEGREE_LON,
    REFERENCE_LAT,
    REFERENCE_LON,
)

SPACING_M = 100.0


def _lonlat(x_m: float, y_m: float) -> tuple[float, float]:
    return (
        REFERENCE_LON + x_m / METRES_PER_DEGREE_LON,
        REFERENCE_LAT + y_m / METRES_PER_DEGREE_LAT,
    )


def toy_graph() -> nx.MultiDiGraph[Any]:
    """The grid above, with OSMnx-style node and edge attributes."""
    graph: nx.MultiDiGraph[Any] = nx.MultiDiGraph()
    positions = {1: (0, 1), 2: (1, 1), 3: (2, 1), 4: (0, 0), 5: (1, 0), 6: (2, 0)}
    for node, (col, row) in positions.items():
        lon, lat = _lonlat(col * SPACING_M, row * SPACING_M)
        graph.add_node(node, x=lon, y=lat)

    def street(u: int, v: int, name: str, way: int, oneway: bool = False) -> None:
        graph.add_edge(
            u, v, length=SPACING_M, name=name, osmid=way, oneway=oneway, reversed=False
        )
        if not oneway:
            graph.add_edge(
                v,
                u,
                length=SPACING_M,
                name=name,
                osmid=way,
                oneway=False,
                reversed=True,
            )

    street(1, 2, "A Street", 10)
    street(2, 3, "A Street", 10)
    street(4, 5, "B Street", 11)
    street(5, 6, "B Street", 11)
    street(4, 1, "1st Avenue", 12)
    street(5, 2, "2nd Avenue", 13, oneway=True)  # northbound only
    street(6, 3, "3rd Avenue", 14)
    for _, _, data in graph.edges(data=True):
        data["kind"] = "surface"
        data["lanes_per_direction"] = 1
        data["speed_mph"] = 25.0
        data["speed_source"] = "default"
    return graph
