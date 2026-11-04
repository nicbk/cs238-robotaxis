"""Snap named places (portals, depots) to surface junctions of the graph."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import networkx as nx
import numpy as np

from cs238_robotaxis.geo import lonlat_to_xy
from cs238_robotaxis.network.config import Site


@dataclass(frozen=True)
class SnappedSite:
    """A site and the graph junction it was snapped to."""

    site: Site
    node: Any
    candidates: int  # junctions where the two streets meet (1 = unambiguous)
    snap_distance_m: float  # for coordinate sites: distance to the junction


class SiteNotFoundError(LookupError):
    """No junction matches a site."""


def snap_site(graph: nx.MultiDiGraph[Any], site: Site) -> SnappedSite:
    """Find the surface junction for one site.

    By street names: a junction with incident segments named from both
    groups. A divided road meets a cross street at several junctions; the one
    nearest their centroid is used, and the count is reported.

    Raises:
        SiteNotFoundError: if no junction matches.
    """
    if site.streets:
        first, second = (set(group) for group in site.streets)
        candidates = [
            node
            for node in graph.nodes
            if _names_at(graph, node) & first and _names_at(graph, node) & second
        ]
        if not candidates:
            raise SiteNotFoundError(
                f"no junction where {site.streets} meet ({site.name})"
            )
        xy = _xy(graph, candidates)
        centroid = xy.mean(axis=0)
        best = int(np.argmin(np.linalg.norm(xy - centroid, axis=1)))
        return SnappedSite(site, candidates[best], len(candidates), 0.0)
    if site.lon is None or site.lat is None:
        raise SiteNotFoundError(f"site {site.name} has neither streets nor coordinates")
    nodes = list(graph.nodes)
    xy = _xy(graph, nodes)
    tx, ty = lonlat_to_xy(np.array([site.lon]), np.array([site.lat]))
    distance = np.hypot(xy[:, 0] - tx[0], xy[:, 1] - ty[0])
    best = int(np.argmin(distance))
    return SnappedSite(site, nodes[best], 1, float(distance[best]))


def _names_at(graph: nx.MultiDiGraph[Any], node: Any) -> set[str]:
    names: set[str] = set()
    for _, _, data in [
        *graph.in_edges(node, data=True),
        *graph.out_edges(node, data=True),
    ]:
        value = data.get("name")
        values: list[Any] = list(value) if isinstance(value, list) else [value]  # pyright: ignore[reportUnknownArgumentType]
        names.update(str(v) for v in values if v)
    return names


def _xy(graph: nx.MultiDiGraph[Any], nodes: list[Any]) -> np.ndarray:
    lon = np.array([graph.nodes[n]["x"] for n in nodes], dtype=np.float64)
    lat = np.array([graph.nodes[n]["y"] for n in nodes], dtype=np.float64)
    x, y = lonlat_to_xy(lon, lat)
    return np.stack([x, y], axis=1)
