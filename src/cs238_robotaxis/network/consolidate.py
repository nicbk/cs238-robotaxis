"""Merge junctions that are close together into one junction.

Decided (author, 2026-11-05; research/simulation/road-network.md, decision
4): a divided intersection becomes one junction. OpenStreetMap draws each
carriageway of a divided road as its own line, so where two divided roads
cross there are four junctions joined by short inner segments. In the queue
simulator those inner segments hold one to three vehicles and form a loop
that fills and locks (research/simulation/queue-simulator.md, gridlock
diagnosis). OSMnx's `consolidate_intersections` merges such clusters: it
buffers every junction by half the merge distance, merges junctions whose
buffers overlap and that are connected to each other, places the merged
junction at their centroid, drops the segments inside a cluster, and extends
the remaining segments' geometry (and length) to the new point.

Headings are measured before merging and kept on each segment
(`start_bearing_deg`, `end_bearing_deg`). The merge extends a segment with a
short straight piece to the new junction, at whatever angle the centroid
lies, and turns (straight, left, right, U-turn) and stop-sign matching are
judged from the heading at a segment's ends: that piece would decide them.

Dead ends are kept (`dead_ends=True`): the default would delete them, and
the network keeps its cul-de-sacs. Merged junctions are relabelled to the
smallest OSM node id among their members, so junction ids stay OSM ids.
"""

# OSMnx (and networkx) has no complete type information, so values coming
# from it are "unknown" to basedpyright. Only those checks are relaxed, in
# this file only (research/coding-conventions/index.md).
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false

from __future__ import annotations

from typing import Any

import networkx as nx


def merge_close_junctions(
    graph: nx.MultiDiGraph[Any], merge_distance_m: float
) -> tuple[nx.MultiDiGraph[Any], dict[str, int]]:
    """The graph with junctions closer than `merge_distance_m` merged.

    Args:
        graph: an OSMnx drive graph in lon/lat (EPSG:4326).
        merge_distance_m: junctions closer than this, and connected to each
            other, become one junction.

    Returns:
        The merged graph, in lon/lat, with integer OSM node ids, and counts
        for the build report.
    """
    import osmnx as ox

    from cs238_robotaxis.network.geometry import end_bearings, segment_polyline

    graph = graph.copy()
    for u, v, data in graph.edges(data=True):
        start, end = end_bearings(segment_polyline(graph, u, v, data))
        data["start_bearing_deg"], data["end_bearing_deg"] = start, end

    projected = ox.project_graph(graph)
    merged = ox.simplification.consolidate_intersections(
        projected,
        tolerance=merge_distance_m / 2.0,  # a buffer radius per junction
        rebuild_graph=True,
        dead_ends=True,
        reconnect_edges=True,
    )
    if not isinstance(merged, nx.MultiDiGraph):  # only with rebuild_graph=False
        raise TypeError("consolidate_intersections did not return a graph")
    merged = ox.project_graph(merged, to_latlong=True)

    def osm_id(original: int | list[int]) -> int:
        return min(original) if isinstance(original, list) else int(original)

    labels = {
        node: osm_id(data["osmid_original"]) for node, data in merged.nodes(data=True)
    }
    merged = nx.relabel_nodes(merged, labels)
    clusters = [
        len(d["osmid_original"])
        for _, d in merged.nodes(data=True)
        if isinstance(d["osmid_original"], list)
    ]
    report = {
        "junctions_before": graph.number_of_nodes(),
        "segments_before": graph.number_of_edges(),
        "junctions_after": merged.number_of_nodes(),
        "segments_after": merged.number_of_edges(),
        "merged_junctions": len(clusters),
        "largest_merge": max(clusters, default=1),
    }
    return merged, report
