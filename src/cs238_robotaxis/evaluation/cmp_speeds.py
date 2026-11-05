"""Compare simulated peak speeds with the CMP's measured speeds.

Decided (research/evaluation/metrics.md, decision 3 and proposal 7): the
surface-only setups (H, S0, L0) are checked against the CMP's measured AM-peak
(7-9 a.m.) and PM-peak (4:30-6:30 p.m.) speeds per segment; 2015 is the
reference year (the trip matrix's), 2025 is reported beside it.

Matching (agent's choices, awaiting review): a network segment belongs to a
CMP segment if its midpoint lies within `MATCH_DISTANCE_M` of the CMP line
and it runs within `MATCH_ANGLE_DEG` of the CMP line's direction of travel
there. CMP polylines are drawn from their 'to' end to their 'from' end, so
they are reversed first (checked: 238 of 245 run opposite to their stated
direction, the other 7 are oblique). A CMP segment's simulated speed in a
window is its matched length over the sum of the matched segments' mean
traversal times; it is reported only if segments with traversals cover at
least `MIN_COVERAGE` of its length. Freeway CMP segments match nothing,
because freeways are not in the network.
"""

from __future__ import annotations

# shapely ships incomplete types; only these checks are relaxed, in this file.
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
import csv
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from jaxtyping import Float, Int

from cs238_robotaxis.geo import bearing_deg, heading_change_deg, lonlat_to_xy
from cs238_robotaxis.network.road_network import RoadNetwork, SegmentKind

MATCH_DISTANCE_M = (
    40.0  # CMP lines sit about 24 m off the centreline (drawn per direction)
)
MATCH_ANGLE_DEG = 45.0
MIN_COVERAGE = 0.5
METRES_PER_MILE = 1609.344


@dataclass(frozen=True)
class CmpMatch:
    """Network segments making up each CMP segment."""

    cmp_id: Int[np.ndarray, " C"]
    name: list[str]
    length_m: Float[np.ndarray, " C"]
    members: list[np.ndarray]  # network segment indices per CMP segment


def match_cmp_segments(network: RoadNetwork, segments_json: Path) -> CmpMatch:
    """Find the network segments that run along each CMP segment."""
    from shapely import STRtree
    from shapely.geometry import LineString, Point

    rows = json.loads(segments_json.read_text())
    surface = np.flatnonzero(network.segment_kind == int(SegmentKind.SURFACE))
    fx, fy = (
        network.junction_x_m[network.segment_from],
        network.junction_y_m[network.segment_from],
    )
    tx, ty = (
        network.junction_x_m[network.segment_to],
        network.junction_y_m[network.segment_to],
    )
    mid = np.stack([(fx + tx) / 2, (fy + ty) / 2], axis=1)
    heading = np.array(
        [bearing_deg(float(a), float(b)) for a, b in zip(tx - fx, ty - fy, strict=True)]
    )
    tree = STRtree([Point(p) for p in mid[surface]])

    ids, names, lengths, members = [], [], [], []
    for row in rows:
        coords = np.asarray(
            json.loads(row["geometry"])["coordinates"], dtype=np.float64
        )[::-1]
        x, y = lonlat_to_xy(coords[:, 0], coords[:, 1])
        line = LineString(np.stack([x, y], axis=1))
        found: list[int] = []
        # "dwithin" tests the true distance; a plain query would return every
        # point inside the buffer's bounding box (whole parallel streets).
        for k in tree.query(line, predicate="dwithin", distance=MATCH_DISTANCE_M):
            s = int(surface[int(k)])
            along = line.project(Point(mid[s]))
            a = line.interpolate(max(0.0, along - 10.0))
            b = line.interpolate(min(line.length, along + 10.0))
            direction = bearing_deg(b.x - a.x, b.y - a.y)
            if abs(heading_change_deg(float(heading[s]), direction)) <= MATCH_ANGLE_DEG:
                found.append(s)
        ids.append(int(row["cmp_segid"]))
        span = f"{row['cmp_from']} to {row['cmp_to']}"
        names.append(f"{row['cmp_name']}: {span} ({row['direction']})")
        lengths.append(float(row["length"]) * METRES_PER_MILE)
        members.append(np.array(sorted(found), dtype=np.int64))
    return CmpMatch(np.array(ids), names, np.array(lengths), members)


def simulated_cmp_speeds_mph(
    match: CmpMatch,
    network: RoadNetwork,
    traversal_time_sum_s: Float[np.ndarray, " S"],
    traversal_count: Int[np.ndarray, " S"],
) -> Float[np.ndarray, " C"]:
    """Simulated speed per CMP segment (mph), NaN without enough coverage."""
    speeds = np.full(len(match.cmp_id), np.nan)
    for c, segs in enumerate(match.members):
        if len(segs) == 0:
            continue
        seen = segs[traversal_count[segs] > 0]
        length = network.segment_length_m[segs].sum()
        if (
            len(seen) == 0
            or network.segment_length_m[seen].sum() < MIN_COVERAGE * length
        ):
            continue
        mean_time = traversal_time_sum_s[seen] / traversal_count[seen]
        mps = network.segment_length_m[seen].sum() / mean_time.sum()
        speeds[c] = mps * 3600.0 / METRES_PER_MILE
    return speeds


def measured_speeds(
    speeds_2015_json: Path, am_2025_csv: Path, pm_2025_csv: Path
) -> pd.DataFrame:
    """Measured speeds (mph) per CMP segment: 2015 and 2025, AM and PM."""
    table: dict[int, dict[str, float]] = {}
    for row in json.loads(speeds_2015_json.read_text()):
        if row["auto_speed"] is not None:
            table.setdefault(int(row["cmp_segid"]), {})[
                f"{row['period'].lower()}_2015"
            ] = float(row["auto_speed"])
    for period, path in (("am", am_2025_csv), ("pm", pm_2025_csv)):
        with path.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                value = row.get("2025", "").strip()
                if row.get("cmp id") and value not in ("", "-"):
                    try:
                        table.setdefault(int(row["cmp id"]), {})[f"{period}_2025"] = (
                            float(value)
                        )
                    except ValueError:
                        continue
    frame = pd.DataFrame.from_dict(table, orient="index")
    frame.index.name = "cmp_id"
    return frame
