"""The road network as torch tensors, plus what the simulator derives from it.

Shapes: J junctions, S segments, M movements (see network/road_network.py).
Units: metres, seconds, vehicles. All integer tensors are int64; all real
tensors float64, so that times up to a day stay exact to well below a step.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from jaxtyping import Bool, Float, Int
from torch import Tensor

from cs238_robotaxis.network.road_network import RoadNetwork, SegmentKind, Turn
from cs238_robotaxis.simulation.config import SimulationConfig


@dataclass(frozen=True)
class NetworkTensors:
    """Static per-junction, per-segment and per-movement quantities."""

    num_junctions: int
    num_segments: int
    num_movements: int
    junction_control: Int[Tensor, " J"]
    junction_signal: Int[Tensor, " J"]
    segment_from: Int[Tensor, " S"]
    segment_to: Int[Tensor, " S"]
    segment_kind: Int[Tensor, " S"]
    segment_robotaxi_only: Bool[Tensor, " S"]
    segment_stop: Bool[Tensor, " S"]
    segment_travel_time_s: Float[Tensor, " S"]  # free flow, length / speed limit
    segment_storage: Int[Tensor, " S"]  # vehicles the segment can hold
    segment_rate_per_s: Float[Tensor, " S"]  # discharge (and entry) capacity
    segment_end_bearing_deg: Float[Tensor, " S"]
    segment_lanes: Int[Tensor, " S"]
    movement_from: Int[Tensor, " M"]
    movement_to: Int[Tensor, " M"]
    movement_turn: Int[Tensor, " M"]
    movement_legal: Bool[Tensor, " M"]  # U-turns only at dead ends
    movement_tunnel_through: Bool[Tensor, " M"]  # tunnel -> tunnel (goes first)
    movement_key: Int[Tensor, " M"]  # from * S + to, sorted ascending

    @staticmethod
    def from_network(network: RoadNetwork, config: SimulationConfig) -> NetworkTensors:
        """Convert and derive. Movements are re-sorted by (from, to)."""

        def i64(a: object) -> Tensor:
            return torch.as_tensor(a, dtype=torch.int64)

        def f64(a: object) -> Tensor:
            return torch.as_tensor(a, dtype=torch.float64)

        num_segments = network.num_segments
        kind = i64(network.segment_kind)
        lanes = i64(network.segment_lanes)
        length = f64(network.segment_length_m)
        speed = f64(network.segment_speed_limit_mps)
        surface = kind == int(SegmentKind.SURFACE)
        per_lane = config.surface_saturation_flow_veh_per_h_per_lane / 3600.0
        rate = torch.where(
            surface,
            lanes.to(torch.float64) * per_lane,
            1.0 / network.tunnel_min_headway_s,
        )
        storage = torch.clamp(
            torch.floor(length * lanes.to(torch.float64) / config.jam_spacing_m), min=1
        ).to(torch.int64)

        m_from = i64(network.movement_from_segment)
        m_to = i64(network.movement_to_segment)
        key = m_from * num_segments + m_to
        order = torch.argsort(key)
        m_from, m_to, key = m_from[order], m_to[order], key[order]
        turn = i64(network.movement_turn)[order]

        # A U-turn is legal only where there is no other way on: when every
        # movement of the segment is a U-turn. That is a dead end, and also
        # the hairpins and two-segment loops at the ends of some cul-de-sacs,
        # whose exits all turn back sharply (queue-simulator.md, decision 3).
        u_turn = turn == int(Turn.U_TURN)
        other_ways = torch.bincount(m_from[~u_turn], minlength=num_segments)
        legal = ~u_turn | (other_ways[m_from] == 0)
        tunnel = kind == int(SegmentKind.TUNNEL)

        return NetworkTensors(
            num_junctions=network.num_junctions,
            num_segments=num_segments,
            num_movements=len(m_from),
            junction_control=i64(network.junction_control),
            junction_signal=i64(network.junction_signal),
            segment_from=i64(network.segment_from),
            segment_to=i64(network.segment_to),
            segment_kind=kind,
            segment_robotaxi_only=torch.as_tensor(network.segment_robotaxi_only),
            segment_stop=torch.as_tensor(network.segment_stop),
            segment_travel_time_s=length / speed,
            segment_storage=storage,
            segment_rate_per_s=rate,
            segment_end_bearing_deg=f64(network.segment_end_bearing_deg),
            segment_lanes=lanes,
            movement_from=m_from,
            movement_to=m_to,
            movement_turn=turn,
            movement_legal=legal,
            movement_tunnel_through=tunnel[m_from] & tunnel[m_to],
            movement_key=key,
        )

    def movement_between(
        self, from_segment: Int[Tensor, " n"], to_segment: Int[Tensor, " n"]
    ) -> Int[Tensor, " n"]:
        """Movement index joining each pair of segments, or -1 if none."""
        key = from_segment * self.num_segments + to_segment
        position = torch.searchsorted(self.movement_key, key)
        position = torch.clamp(position, max=self.num_movements - 1)
        found = self.movement_key[position] == key
        return torch.where(found, position, torch.full_like(position, -1))
