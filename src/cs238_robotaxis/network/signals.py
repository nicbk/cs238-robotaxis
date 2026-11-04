"""Attach SFMTA traffic signals to graph junctions.

Decided source: the SFMTA inventory, not OSM (research/simulation/
road-network.md). A divided-road intersection is several graph junctions, so
one signal controls a *group*: every surface junction within the attach
radius of the signal, assigned to the nearest signal if several are in reach.
All junctions of a group share one timing plan and offset (feature 3). A
signal with no junction in reach is reported for a hand check, never dropped
silently.
"""

# scipy ships no type stubs, so cKDTree and its results are "unknown" to
# basedpyright. Only the checks below are relaxed, in this file only;
# everything else stays strict (research/coding-conventions/index.md).
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
# pyright: reportMissingTypeStubs=false
# pyright: reportAttributeAccessIssue=false

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from jaxtyping import Float, Int

from cs238_robotaxis.geo import lonlat_to_xy


@dataclass(frozen=True)
class SfmtaSignal:
    """One operating SFMTA signal."""

    sfmta_id: str
    lon: float
    lat: float
    type: str
    name: str


def load_operating_signals(
    path: Path, signal_types: tuple[str, ...]
) -> list[SfmtaSignal]:
    """SFMTA inventory rows of the operating signal types, with a location."""
    keep = set(signal_types)
    signals: list[SfmtaSignal] = []
    for row in json.loads(path.read_text()):
        if row.get("type") not in keep or not row.get("shape"):
            continue
        lon, lat = row["shape"]["coordinates"][:2]
        signals.append(
            SfmtaSignal(
                sfmta_id=str(row.get("objectid")),
                lon=float(lon),
                lat=float(lat),
                type=str(row["type"]),
                name=f"{row.get('street1', '')} & {row.get('street2', '')}",
            )
        )
    return signals


def assign_signal_groups(
    junction_xy: Float[np.ndarray, "junctions 2"],
    signal_xy: Float[np.ndarray, "signals 2"],
    radius_m: float,
) -> tuple[Int[np.ndarray, " junctions"], Int[np.ndarray, " unmatched"]]:
    """Signal index controlling each junction (-1 for none), and unmatched signals.

    Args:
        junction_xy: surface junctions, metres.
        signal_xy: operating signals, metres.
        radius_m: a junction within this distance of a signal belongs to it.

    Returns:
        `junction_signal`, the index into `signal_xy` per junction or -1, and
        the indices of signals with no junction in reach.
    """
    from scipy.spatial import cKDTree

    junction_signal = np.full(len(junction_xy), -1, dtype=np.int64)
    if len(signal_xy) == 0:
        return junction_signal, np.zeros(0, dtype=np.int64)
    distance, nearest = cKDTree(signal_xy).query(junction_xy)
    in_reach = distance <= radius_m
    junction_signal[in_reach] = nearest[in_reach]
    matched = np.zeros(len(signal_xy), dtype=bool)
    matched[junction_signal[in_reach]] = True
    return junction_signal, np.flatnonzero(~matched)


def signal_xy(signals: list[SfmtaSignal]) -> Float[np.ndarray, "signals 2"]:
    """Signal locations in local metres."""
    lon = np.array([s.lon for s in signals], dtype=np.float64)
    lat = np.array([s.lat for s in signals], dtype=np.float64)
    x, y = lonlat_to_xy(lon, lat)
    return np.stack([x, y], axis=1)
