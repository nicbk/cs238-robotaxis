"""Fixed-time signal plans: which approach is green at a given time.

Rules: research/scenario-and-data/signal-timing.md (decided) and the
"Signals" interpretation in research/simulation/queue-simulator.md.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from jaxtyping import Bool, Float, Int
from torch import Tensor

from cs238_robotaxis.network.road_network import RoadNetwork, SegmentKind
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.network_tensors import NetworkTensors
from cs238_robotaxis.tensors import int_list


@dataclass(frozen=True)
class SignalPlans:
    """Per signal (G) and per segment (S) timing, fixed for a scenario."""

    offset_s: Float[Tensor, " G"]
    phase_a_s: Float[Tensor, " G"]  # duration of phase A; phase B = cycle - A
    segment_signal: Int[Tensor, " S"]  # signal the segment's end is gated by, or -1
    segment_phase: Int[Tensor, " S"]  # 0 = phase A, 1 = phase B
    cycle_s: float
    lost_s: float

    def green(self, time_s: float) -> Bool[Tensor, " S"]:
        """Whether each segment may discharge at `time_s` (True if unsignalled)."""
        if len(self.offset_s) == 0:
            return torch.ones(len(self.segment_signal), dtype=torch.bool)
        signal = self.segment_signal.clamp(min=0)
        position = torch.remainder(time_s + self.offset_s[signal], self.cycle_s)
        phase_a = self.phase_a_s[signal]
        green_a = position < phase_a - self.lost_s
        green_b = (position >= phase_a) & (position < self.cycle_s - self.lost_s)
        green = torch.where(self.segment_phase == 0, green_a, green_b)
        return green | (self.segment_signal < 0)


def build_signal_plans(
    network: RoadNetwork, tensors: NetworkTensors, config: SimulationConfig
) -> SignalPlans:
    """Assign approaches to phases, size the phases, and draw the offsets."""
    num_signals = len(network.signal_lon)
    seg_from, seg_to = tensors.segment_from, tensors.segment_to
    sig_to = tensors.junction_signal[seg_to]
    sig_from = tensors.junction_signal[seg_from]
    # Approaches: segments ending at a signalled junction, except segments
    # inside one divided intersection (both ends in the same signal group),
    # which are not stopped a second time.
    approach = (sig_to >= 0) & (sig_from != sig_to)
    bearing = _approach_bearings(network, tensors)

    phase = torch.zeros(tensors.num_segments, dtype=torch.int64)
    lanes_a = torch.zeros(num_signals, dtype=torch.float64)
    lanes_b = torch.zeros(num_signals, dtype=torch.float64)
    approaches = torch.nonzero(approach).flatten()
    ramp = tensors.segment_kind == int(SegmentKind.RAMP)
    by_signal: dict[int, list[int]] = {}
    for s in int_list(approaches):
        by_signal.setdefault(int(sig_to[s]), []).append(s)
    for g, segs in by_signal.items():
        street = [s for s in segs if not bool(ramp[s])] or segs
        widest = max(street, key=lambda s: (int(tensors.segment_lanes[s]), -s))
        axis = float(bearing[widest]) % 180.0
        for s in segs:
            diff = abs(float(bearing[s]) % 180.0 - axis)
            diff = min(diff, 180.0 - diff)
            phase[s] = 0 if diff <= config.phase_axis_tolerance_deg else 1
        a = [int(tensors.segment_lanes[s]) for s in segs if int(phase[s]) == 0]
        b = [int(tensors.segment_lanes[s]) for s in segs if int(phase[s]) == 1]
        lanes_a[g] = max(a, default=0)
        lanes_b[g] = max(b, default=0)

    cycle = config.cycle_s
    total = torch.clamp(lanes_a + lanes_b, min=1.0)
    phase_a = torch.clamp(
        cycle * lanes_a / total, config.phase_min_s, config.phase_max_s
    )

    if config.portal_signal_priority:
        phase_a = _apply_portal_priority(network, tensors, phase, phase_a, config)

    generator = torch.Generator().manual_seed(
        _derived_seed(config.seed, "signal_offsets")
    )
    offset = torch.rand(num_signals, generator=generator, dtype=torch.float64) * cycle
    segment_signal = torch.where(approach, sig_to, torch.full_like(sig_to, -1))
    return SignalPlans(
        offset_s=offset,
        phase_a_s=phase_a,
        segment_signal=segment_signal,
        segment_phase=phase,
        cycle_s=cycle,
        lost_s=config.lost_time_per_phase_s,
    )


def _approach_bearings(
    network: RoadNetwork, tensors: NetworkTensors
) -> Float[Tensor, " S"]:
    """Final heading of each segment; for ramps, the heading of their tunnel.

    A ramp starts or ends at a tunnel junction placed at the portal itself, so
    its own geometry has no direction. It is given the direction of the
    tunnel it serves, which is the corridor street's direction.
    """
    bearing = tensors.segment_end_bearing_deg.clone()
    tunnel = tensors.segment_kind == int(SegmentKind.TUNNEL)
    ramp = tensors.segment_kind == int(SegmentKind.RAMP)
    tunnel_bearing_at: dict[int, float] = {}
    for s in int_list(torch.nonzero(tunnel).flatten()):
        heading = float(tensors.segment_end_bearing_deg[s])
        tunnel_bearing_at.setdefault(int(tensors.segment_from[s]), heading)
        tunnel_bearing_at[int(tensors.segment_to[s])] = heading
    for s in int_list(torch.nonzero(ramp).flatten()):
        node = int(tensors.segment_from[s])  # exit ramps start in the tunnel
        if node not in tunnel_bearing_at:
            node = int(tensors.segment_to[s])
        bearing[s] = tunnel_bearing_at.get(node, float(bearing[s]))
    del network
    return bearing


def _apply_portal_priority(
    network: RoadNetwork,
    tensors: NetworkTensors,
    phase: Int[Tensor, " S"],
    phase_a: Float[Tensor, " G"],
    config: SimulationConfig,
) -> Float[Tensor, " G"]:
    """+10 s for the corridor phase at signalled portal junctions.

    The corridor phase is the phase of the exit ramps into the portal
    junction. The cross phase keeps at least `priority_cross_min_s`.
    """
    phase_a = phase_a.clone()
    ramp = tensors.segment_kind == int(SegmentKind.RAMP)
    cycle = config.cycle_s
    for junction in int_list(network.portal_junction):
        g = int(tensors.junction_signal[junction])
        if g < 0:
            continue  # unsignalled portal: a two-way stop instead
        into = torch.nonzero(ramp & (tensors.segment_to == junction)).flatten()
        if len(into) == 0:
            continue
        corridor = int(phase[int(into[0])])
        if corridor == 0:
            phase_a[g] = min(
                float(phase_a[g]) + config.portal_priority_s,
                cycle - config.priority_cross_min_s,
            )
        else:
            phase_a[g] = max(
                float(phase_a[g]) - config.portal_priority_s,
                config.priority_cross_min_s,
            )
    return phase_a


def _derived_seed(seed: int, name: str) -> int:
    """A 63-bit seed for one consumer of randomness, from the scenario seed."""
    import hashlib

    digest = hashlib.sha256(f"{seed}/{name}".encode()).digest()
    return int.from_bytes(digest[:8], "big") >> 1
