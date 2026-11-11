"""Lanes per direction for each graph segment, from OSM lane tags.

Rule (author, 2026-11-04: "one lane each way unless labeled"; the details are
the agent's reading, awaiting review):
- a one-way segment has the way's `lanes` count;
- a two-way segment uses `lanes:forward` or `lanes:backward` for its
  direction if tagged, otherwise half the way's `lanes` (rounded down, at
  least 1);
- where simplification merged several OSM ways into one segment and their
  counts differ, the smallest count is used: the narrowest stretch limits
  the segment;
- with no lane tags, the count of the nearest tagged segment of the same
  street (author, 2026-11-06: "fix these three", after the S1 gridlock
  diagnosis found streets switching between 1 and 3 lanes where stretches
  lacked tags; research/simulation/road-network.md, decision 5). "Same
  street": segments that share a junction, share a name and are both
  one-way or both two-way; "nearest": fewest such steps, ties to the
  smaller count. Only a street with no tagged stretch at all gets one lane.
"""

from __future__ import annotations

from collections import deque
from typing import Any

import networkx as nx


def parse_lane_counts(value: Any) -> list[int]:
    """All positive lane counts in an OSM value ("2", "2;3", ["1", "2"], None)."""
    if value is None:
        return []
    items: list[Any] = list(value) if isinstance(value, list) else [value]  # pyright: ignore[reportUnknownArgumentType]
    counts: list[int] = []
    for item in items:
        for part in str(item).split(";"):
            part = part.strip()
            if part.isdigit() and int(part) > 0:
                counts.append(int(part))
    return counts


def lanes_per_direction(edge: dict[str, Any], default: int) -> int:
    """Lanes in the direction of travel of one graph segment, or `default`."""
    tagged = tagged_lanes_per_direction(edge)
    return default if tagged is None else tagged


def tagged_lanes_per_direction(edge: dict[str, Any]) -> int | None:
    """Lanes in the direction of travel from the segment's own tags, if any.

    Args:
        edge: OSMnx edge attributes (`oneway`, `reversed`, `lanes`,
            `lanes:forward`, `lanes:backward`).
    """
    oneway = _as_flags(edge.get("oneway"))
    if all(oneway):
        total = parse_lane_counts(edge.get("lanes"))
        return min(total) if total else None
    # Two-way: `reversed` says whether this segment runs against the OSM way's
    # drawing direction, which is the direction `lanes:forward` refers to.
    reversed_flags = _as_flags(edge.get("reversed"))
    directional_tag = "lanes:backward" if all(reversed_flags) else "lanes:forward"
    directional = parse_lane_counts(edge.get(directional_tag))
    if directional and len(set(reversed_flags)) == 1:
        return min(directional)
    total = parse_lane_counts(edge.get("lanes"))
    if total:
        return max(1, min(total) // 2)
    return None


def assign_lanes(graph: nx.MultiDiGraph[Any], default: int) -> dict[str, int]:
    """Set `lanes_per_direction` and `lanes_source` on every edge of `graph`.

    `lanes_source` is "tag" (the segment's own tags), "street" (the nearest
    tagged segment of the same street) or "default". Returns the count of
    segments per source.
    """
    edges = list(graph.edges(keys=True, data=True))
    tagged = [tagged_lanes_per_direction(data) for _, _, _, data in edges]
    names = [_names(data) for _, _, _, data in edges]
    oneway = [all(_as_flags(data.get("oneway"))) for _, _, _, data in edges]
    at_node: dict[Any, list[int]] = {}
    for i, (u, v, _, _) in enumerate(edges):
        at_node.setdefault(u, []).append(i)
        at_node.setdefault(v, []).append(i)

    def same_street(i: int, j: int) -> bool:
        return oneway[i] == oneway[j] and bool(names[i] & names[j])

    counts = {"tag": 0, "street": 0, "default": 0}
    for i, (_, _, _, data) in enumerate(edges):
        if tagged[i] is not None:
            data["lanes_per_direction"], data["lanes_source"] = tagged[i], "tag"
            counts["tag"] += 1
            continue
        found = _nearest_tagged(i, edges, tagged, at_node, same_street)
        if found is None:
            data["lanes_per_direction"], data["lanes_source"] = default, "default"
            counts["default"] += 1
        else:
            data["lanes_per_direction"], data["lanes_source"] = found, "street"
            counts["street"] += 1
    return counts


def _nearest_tagged(
    start: int,
    edges: list[tuple[Any, Any, Any, dict[str, Any]]],
    tagged: list[int | None],
    at_node: dict[Any, list[int]],
    same_street: Any,
) -> int | None:
    """Breadth-first along the same street; the smallest count at the nearest step."""
    if not edges[start][3].get("name"):
        return None
    seen = {start}
    frontier = deque([start])
    while frontier:
        level: list[int] = []
        for _ in range(len(frontier)):
            i = frontier.popleft()
            u, v = edges[i][0], edges[i][1]
            for j in at_node[u] + at_node[v]:
                if j not in seen and same_street(i, j):
                    seen.add(j)
                    level.append(j)
        found = [tagged[j] for j in level if tagged[j] is not None]
        if found:
            return min(c for c in found if c is not None)
        frontier.extend(level)
    return None


def _names(edge: dict[str, Any]) -> frozenset[str]:
    value = edge.get("name")
    items: list[Any] = list(value) if isinstance(value, list) else [value]  # pyright: ignore[reportUnknownArgumentType]
    return frozenset(str(item) for item in items if item)


def _as_flags(value: Any) -> list[bool]:
    items: list[Any] = list(value) if isinstance(value, list) else [value]  # pyright: ignore[reportUnknownArgumentType]
    return [str(item) == "True" for item in items]
