"""Releasing locked rings of full segments.

A queue model with storage can lock: a ring of segments, each full, whose
first vehicles each wait for room on the next segment of the ring. Nothing
in the ring can move again, and vehicles inside never finish
(research/simulation/queue-simulator.md, gridlock diagnosis). Real drivers in
such a jam inch forward into gaps no model segment has.

Rule (author, 2026-11-06: "fix these three", after the agent's proposal;
the mechanism, threshold and limits are the agent's, awaiting review;
queue-simulator.md, decision 8): when a ring's segments have had no
departure for `ring_release_after_s` (one signal cycle), each segment of the
ring passes its first vehicle to the next segment of the ring, ignoring
that segment's lack of room. Each segment loses one vehicle and gains about
one, so the ring turns by one place. Vehicles still drive every segment,
for its full travel time; nothing is teleported or removed, and no time is
skipped. Ordinary queues, including long spillback chains that end at a
moving bottleneck, are never touched: only rings qualify.

Published practice: MATSim and SUMO move or remove vehicles stuck longer
than a set time (rejected by the author: it would skew trip times); SUMO can
let a vehicle ignore a blocked junction after waiting, and recommends a wait
no shorter than the longest signal cycle; Saprykin, Chokani and Abhari (2020)
compare three gridlock-resolution strategies for spatial queue models.
Sources in research/sources.md.
"""

from __future__ import annotations

# scipy ships no type stubs; only these checks are relaxed, in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false
import numpy as np
import torch
from jaxtyping import Bool, Float, Int
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from torch import Tensor


def ring_release(
    num_segments: int,
    head_movement: Int[Tensor, " h"],
    movement_from: Int[Tensor, " M"],
    movement_to: Int[Tensor, " M"],
    blocked: Bool[Tensor, " h"],
    idle_s: Float[Tensor, " h"],
    release_after_s: float,
) -> Int[Tensor, " r"]:
    """Movements to release this step: one per segment of each locked ring.

    Args:
        num_segments: S.
        head_movement: the movement of each movement queue's first vehicle
            (h queues with a vehicle).
        movement_from: (M,) the segment each movement leaves.
        movement_to: (M,) the segment each movement enters.
        blocked: per head, its next segment is full and it was not granted a
            departure this step (and is not held by a red light).
        idle_s: per head, seconds since its segment last had a departure.
        release_after_s: how long a ring must have been idle.

    Returns:
        Movement indices (int64), at most one per segment, whose first
        vehicle moves this step regardless of room.
    """
    stuck = blocked & (idle_s >= release_after_s)
    movements = head_movement[stuck]
    if len(movements) < 2:
        return torch.zeros(0, dtype=torch.int64)
    frm = movement_from[movements].numpy()
    to = movement_to[movements].numpy()
    graph = csr_matrix(
        (np.ones(len(frm)), (frm, to)), shape=(num_segments, num_segments)
    )
    _, label = connected_components(graph, directed=True, connection="strong")
    in_ring = (label[frm] == label[to]) & (frm != to)
    if not in_ring.any():
        return torch.zeros(0, dtype=torch.int64)
    # One movement per segment: the one whose segment has been idle longest
    # (they share the segment, so the first in index order).
    candidates = np.flatnonzero(in_ring)
    _, first = np.unique(frm[candidates], return_index=True)
    return movements[torch.as_tensor(candidates[first])]
