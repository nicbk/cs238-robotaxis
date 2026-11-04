"""Classify how each junction is controlled: signal, all-way stop, two-way stop.

Applied after assembly, because matching stop signs needs each segment's
final heading. Rules: research/scenario-and-data/stop-control.md
(author, 2026-11-04) and stop_signs.py.
"""

from __future__ import annotations

import dataclasses

import numpy as np
from jaxtyping import Bool

from cs238_robotaxis.network.road_network import (
    JunctionControl,
    JunctionKind,
    RoadNetwork,
    SegmentKind,
)


def apply_stop_control(
    network: RoadNetwork, sign_stopped: Bool[np.ndarray, " S"]
) -> tuple[RoadNetwork, dict[str, int]]:
    """Set `junction_control` and `segment_stop` from matched stop signs.

    Args:
        network: an assembled network (control fields may be placeholders).
        sign_stopped: per segment, whether a stop sign was matched to its end.

    Returns:
        The updated network, and counts for the build report.
    """
    signalled = network.junction_signal >= 0
    surface_junction = network.junction_kind == int(JunctionKind.SURFACE)
    kind = network.segment_kind
    to = network.segment_to

    # A signal takes precedence over any sign at the same junction.
    stop = sign_stopped & ~signalled[to]
    signs_at_signals = int(np.count_nonzero(sign_stopped & signalled[to]))

    # Exit ramps meeting an unsignalled portal junction stop there.
    ramp_into_surface = (kind == int(SegmentKind.RAMP)) & surface_junction[to]
    stop = stop | (ramp_into_surface & ~signalled[to])

    approaches = (kind == int(SegmentKind.SURFACE)) | ramp_into_surface
    n = network.num_junctions
    approach_count = np.bincount(to[approaches], minlength=n)
    stopped_count = np.bincount(to[approaches & stop], minlength=n)

    control = np.full(n, int(JunctionControl.UNCONTROLLED), dtype=np.int64)
    control[signalled] = int(JunctionControl.SIGNAL)
    unsignalled = surface_junction & ~signalled
    all_way = unsignalled & (stopped_count > 0) & (stopped_count == approach_count)
    two_way = unsignalled & (stopped_count > 0) & (stopped_count < approach_count)
    control[all_way] = int(JunctionControl.ALL_WAY_STOP)
    control[two_way] = int(JunctionControl.TWO_WAY_STOP)

    report = {
        "signs_matched_to_approaches": int(np.count_nonzero(sign_stopped)),
        "signs_ignored_at_signalled_junctions": signs_at_signals,
        "stopped_approaches": int(np.count_nonzero(stop)),
        "all_way_stop_junctions": int(np.count_nonzero(all_way)),
        "two_way_stop_junctions": int(np.count_nonzero(two_way)),
    }
    updated = dataclasses.replace(network, junction_control=control, segment_stop=stop)
    return updated, report
