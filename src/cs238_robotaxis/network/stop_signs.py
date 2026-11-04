"""Attach SFMTA stop signs to the approaches they stop.

Decided (author, 2026-11-04; research/scenario-and-data/stop-control.md,
proposals 1 and 4): each sign is matched to the junction it stands at and to
the incoming segment whose direction of travel matches the sign's
`st_facing`. A junction whose every incoming surface approach is stopped is
an all-way stop; one where only some are is a two-way stop, the unstopped
approaches being the major street. A signal takes precedence. Ramps meeting
an unsignalled portal junction are stopped approaches (proposal 4).

Matching details (agent's choices, awaiting review): junctions within
`radius_m` of the sign are candidates (signs sit at the intersection point:
median 1.8 m from a junction, 98.7% within 30 m); among their incoming
surface segments, the one whose final heading is closest to the sign's
direction wins, if within `max_angle_deg`. Signs without a direction, or with
no segment within reach and angle, are counted as unmatched.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from jaxtyping import Bool, Float, Int

from cs238_robotaxis.geo import heading_change_deg, lonlat_to_xy

# Compass bearing of travel for each `st_facing` value. "NB" stops traffic
# travelling north (agent's reading of the field).
FACING_BEARING_DEG = {
    "NB": 0.0,
    "EB": 90.0,
    "SB": 180.0,
    "WB": 270.0,
    "NE": 45.0,
    "SE": 135.0,
    "SW": 225.0,
    "NW": 315.0,
}


@dataclass(frozen=True)
class StopSign:
    """One SFMTA stop sign."""

    object_id: str
    lon: float
    lat: float
    facing: str | None
    name: str


def load_stop_signs(path: Path) -> list[StopSign]:
    """All rows with a location (11,174 of 11,179 on 2026-11-04)."""
    signs: list[StopSign] = []
    for row in json.loads(path.read_text()):
        if not row.get("shape"):
            continue
        lon, lat = row["shape"]["coordinates"][:2]
        signs.append(
            StopSign(
                object_id=str(row.get("objectid")),
                lon=float(lon),
                lat=float(lat),
                facing=row.get("st_facing"),
                name=f"{row.get('street', '')} at {row.get('x_street', '')}",
            )
        )
    return signs


def match_stop_signs(
    signs: list[StopSign],
    junction_xy: Float[np.ndarray, "J 2"],
    junction_is_surface: Bool[np.ndarray, " J"],
    segment_to: Int[np.ndarray, " S"],
    segment_end_bearing_deg: Float[np.ndarray, " S"],
    segment_is_surface: Bool[np.ndarray, " S"],
    radius_m: float,
    max_angle_deg: float,
) -> tuple[Bool[np.ndarray, " S"], list[tuple[StopSign, str]]]:
    """Which segments end at a stop sign, and the signs that matched none.

    Returns:
        `segment_stopped` per segment, and (sign, reason) for each unmatched
        sign.
    """
    from scipy.spatial import (  # pyright: ignore[reportMissingTypeStubs]
        cKDTree,  # pyright: ignore[reportAttributeAccessIssue, reportUnknownVariableType]
    )

    surface_junctions = np.flatnonzero(junction_is_surface)
    tree = cKDTree(junction_xy[surface_junctions])  # pyright: ignore[reportUnknownVariableType]
    incoming: dict[int, list[int]] = {}
    for s in np.flatnonzero(segment_is_surface).tolist():
        incoming.setdefault(int(segment_to[s]), []).append(s)

    stopped = np.zeros(len(segment_to), dtype=bool)
    unmatched: list[tuple[StopSign, str]] = []
    for sign in signs:
        if sign.facing not in FACING_BEARING_DEG:
            unmatched.append((sign, "no direction"))
            continue
        x, y = lonlat_to_xy(np.array([sign.lon]), np.array([sign.lat]))
        near: list[int] = tree.query_ball_point([float(x[0]), float(y[0])], radius_m)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        best: tuple[float, int] | None = None
        for k in near:  # pyright: ignore[reportUnknownVariableType]
            junction = int(surface_junctions[int(k)])  # pyright: ignore[reportUnknownArgumentType]
            for s in incoming.get(junction, []):
                angle = abs(
                    heading_change_deg(
                        float(segment_end_bearing_deg[s]),
                        FACING_BEARING_DEG[sign.facing],
                    )
                )
                if angle <= max_angle_deg and (best is None or angle < best[0]):
                    best = (angle, s)
        if best is None:
            unmatched.append((sign, "no approach in reach"))
        else:
            stopped[best[1]] = True
    return stopped, unmatched
