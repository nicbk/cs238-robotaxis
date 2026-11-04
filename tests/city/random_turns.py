"""A vectorised random-turn policy, for load tests before real policies exist."""

from __future__ import annotations

import torch
from torch import Tensor

from cs238_robotaxis.simulation.policy import EXIT
from cs238_robotaxis.simulation.simulator import QueueSimulator


class RandomTurnPolicy:
    """Each car takes a random legal, non-tunnel turn; leaves after `hops`."""

    def __init__(self, simulator: QueueSimulator, hops: int, seed: int = 0) -> None:
        net = simulator.net
        allowed = net.movement_legal & ~net.segment_robotaxi_only[net.movement_to]
        movements = torch.nonzero(allowed).flatten()  # sorted by from-segment
        self._movements = movements
        counts = torch.bincount(
            net.movement_from[movements], minlength=net.num_segments
        )
        self._count = counts
        self._start = torch.cumsum(counts, 0) - counts
        self._hops = hops
        self._done = torch.zeros(0, dtype=torch.int64)
        self._generator = torch.Generator().manual_seed(seed)

    def decide(self, simulator: QueueSimulator, vehicles: Tensor) -> Tensor:
        if len(self._done) < len(simulator.vehicle_state):
            extra = len(simulator.vehicle_state) - len(self._done)
            self._done = torch.cat([self._done, torch.zeros(extra, dtype=torch.int64)])
        segment = simulator.vehicle_segment[vehicles]
        count = self._count[segment]
        pick = torch.floor(
            torch.rand(len(vehicles), generator=self._generator, dtype=torch.float64)
            * count
        ).to(torch.int64)
        choice = self._movements[
            (self._start[segment] + pick).clamp(max=len(self._movements) - 1)
        ]
        self._done[vehicles] += 1
        leave = (self._done[vehicles] >= self._hops) | (count == 0)
        self._done[vehicles[leave]] = 0
        return torch.where(leave, torch.full_like(choice, EXIT), choice)
