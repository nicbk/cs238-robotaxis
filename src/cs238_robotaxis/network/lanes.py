"""Lanes per direction for each graph segment, from OSM lane tags.

Rule (author, 2026-11-04: "one lane each way unless labeled"; the details are
the agent's reading, awaiting review):
- a one-way segment has the way's `lanes` count;
- a two-way segment uses `lanes:forward` or `lanes:backward` for its
  direction if tagged, otherwise half the way's `lanes` (rounded down, at
  least 1);
- with no lane tags, one lane;
- where simplification merged several OSM ways into one segment and their
  counts differ, the smallest count is used: the narrowest stretch limits
  the segment.
"""

from typing import Any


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
    """Lanes in the direction of travel of one graph segment.

    Args:
        edge: OSMnx edge attributes (`oneway`, `reversed`, `lanes`,
            `lanes:forward`, `lanes:backward`).
        default: lanes when no tag applies.
    """
    oneway = _as_flags(edge.get("oneway"))
    if all(oneway):
        total = parse_lane_counts(edge.get("lanes"))
        return min(total) if total else default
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
    return default


def _as_flags(value: Any) -> list[bool]:
    items: list[Any] = list(value) if isinstance(value, list) else [value]  # pyright: ignore[reportUnknownArgumentType]
    return [str(item) == "True" for item in items]
