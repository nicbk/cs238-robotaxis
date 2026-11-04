"""The built road network as flat arrays: what the simulator reads.

Index spaces (all int64 indices):
- junctions, `J`: surface junctions (sorted by OSM node id) then tunnel
  junctions;
- segments, `S`: directed road segments, including tunnels and ramps;
- movements, `M`: a vehicle on segment `from` turning onto segment `to` at
  the junction between them (one queue per movement in the simulator);
- signals, `G`: operating SFMTA signals that control at least one junction.

Units: metres, metres per second, degrees (compass bearings, 0 = north,
90 = east). Saved as one `.npz` of arrays plus one JSON of names.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from enum import IntEnum
from pathlib import Path
from typing import Any

import numpy as np
from jaxtyping import Bool, Float, Int


class JunctionKind(IntEnum):
    """What a junction is."""

    SURFACE = 0
    TUNNEL = 1


class SegmentKind(IntEnum):
    """What a segment is. Tunnels and ramps are robotaxi-only."""

    SURFACE = 0
    TUNNEL = 1
    RAMP = 2


class Turn(IntEnum):
    """Turn class of a movement, by change of heading."""

    STRAIGHT = 0
    LEFT = 1
    RIGHT = 2
    U_TURN = 3


class JunctionControl(IntEnum):
    """How traffic through a junction is controlled."""

    UNCONTROLLED = 0  # free, including merges inside the tunnels
    SIGNAL = 1
    ALL_WAY_STOP = 2
    TWO_WAY_STOP = 3  # only the approaches with `segment_stop` stop


class SpeedLimitSource(IntEnum):
    """Where a segment's speed limit came from."""

    DEFAULT = 0
    SFMTA = 1
    SFMTA_NOT_POSTED = 2
    TUNNEL_OR_RAMP = 3


@dataclass(frozen=True)
class RoadNetwork:
    """Arrays describing the network. See the module docstring for index spaces."""

    junction_lon: Float[np.ndarray, " J"]
    junction_lat: Float[np.ndarray, " J"]
    junction_x_m: Float[np.ndarray, " J"]
    junction_y_m: Float[np.ndarray, " J"]
    junction_osm_id: Int[np.ndarray, " J"]  # negative for tunnel junctions
    junction_kind: Int[np.ndarray, " J"]  # JunctionKind
    junction_signal: Int[np.ndarray, " J"]  # index into signals, or -1
    junction_control: Int[np.ndarray, " J"]  # JunctionControl

    segment_from: Int[np.ndarray, " S"]
    segment_to: Int[np.ndarray, " S"]
    segment_length_m: Float[np.ndarray, " S"]
    segment_speed_limit_mps: Float[np.ndarray, " S"]
    segment_speed_limit_source: Int[np.ndarray, " S"]  # SpeedLimitSource
    segment_lanes: Int[np.ndarray, " S"]  # lanes in the direction of travel
    segment_kind: Int[np.ndarray, " S"]  # SegmentKind
    segment_robotaxi_only: Bool[np.ndarray, " S"]
    segment_oneway: Bool[np.ndarray, " S"]  # OSM one-way flag (tunnels: True)
    segment_osm_way_id: Int[np.ndarray, " S"]  # first OSM way id, or -1
    segment_start_bearing_deg: Float[np.ndarray, " S"]
    segment_end_bearing_deg: Float[np.ndarray, " S"]
    # The segment's end is a stop line (stop sign) at an unsignalled junction.
    segment_stop: Bool[np.ndarray, " S"]

    movement_from_segment: Int[np.ndarray, " M"]
    movement_to_segment: Int[np.ndarray, " M"]
    movement_turn: Int[np.ndarray, " M"]  # Turn

    signal_lon: Float[np.ndarray, " G"]
    signal_lat: Float[np.ndarray, " G"]

    portal_junction: Int[np.ndarray, " P"]  # surface junction of each portal
    tunnel_inbound_junctions: Int[np.ndarray, " P"]  # P0 -> P5
    tunnel_outbound_junctions: Int[np.ndarray, " P"]  # P5 -> P0
    depot_junction: Int[np.ndarray, " D"]

    tunnel_min_headway_s: float

    # Names, for reports and plots (kept out of the .npz).
    segment_name: tuple[str, ...]
    signal_name: tuple[str, ...]
    signal_sfmta_object_id: tuple[str, ...]
    portal_name: tuple[str, ...]
    depot_name: tuple[str, ...]

    @property
    def num_junctions(self) -> int:
        """Number of junctions."""
        return len(self.junction_kind)

    @property
    def num_segments(self) -> int:
        """Number of segments."""
        return len(self.segment_kind)

    def save(self, directory: Path) -> None:
        """Write `network.npz` (arrays) and `names.json` (names, scalars)."""
        arrays: dict[str, Any] = {}
        names: dict[str, Any] = {}
        for item in fields(self):
            value = getattr(self, item.name)
            if isinstance(value, np.ndarray):
                arrays[item.name] = value
            else:
                names[item.name] = value
        np.savez_compressed(directory / "network.npz", **arrays)
        (directory / "names.json").write_text(json.dumps(names, indent=1))

    @classmethod
    def load(cls, directory: Path) -> RoadNetwork:
        """Read a network written by `save`."""
        values: dict[str, Any] = {}
        with np.load(directory / "network.npz") as data:
            for name in data.files:
                values[name] = data[name]
        names: dict[str, Any] = json.loads((directory / "names.json").read_text())
        for name, value in names.items():
            values[name] = tuple(value) if isinstance(value, list) else value  # pyright: ignore[reportUnknownArgumentType]
        return cls(**values)

    def summary(self) -> dict[str, Any]:
        """Counts for reports."""
        kind = self.segment_kind
        return {
            "junctions_surface": count(self.junction_kind == int(JunctionKind.SURFACE)),
            "junctions_tunnel": count(self.junction_kind == int(JunctionKind.TUNNEL)),
            "segments_surface": count(kind == int(SegmentKind.SURFACE)),
            "segments_tunnel": count(kind == int(SegmentKind.TUNNEL)),
            "segments_ramp": count(kind == int(SegmentKind.RAMP)),
            "movements": len(self.movement_turn),
            "signals": len(self.signal_lon),
            "signalled_junctions": count(self.junction_signal >= 0),
            "all_way_stop_junctions": count(
                self.junction_control == int(JunctionControl.ALL_WAY_STOP)
            ),
            "two_way_stop_junctions": count(
                self.junction_control == int(JunctionControl.TWO_WAY_STOP)
            ),
            "portals": len(self.portal_junction),
            "depots": len(self.depot_junction),
        }


def count(mask: Bool[np.ndarray, " n"]) -> int:
    """Number of True entries."""
    return int(np.count_nonzero(mask))


def as_plain_dict(network: RoadNetwork) -> dict[str, Any]:
    """The dataclass as a dict (arrays included), for tests and debugging."""
    return asdict(network)
