"""What a policy must provide to drive vehicles through the simulator."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from jaxtyping import Int
from torch import Tensor

if TYPE_CHECKING:
    from cs238_robotaxis.simulation.simulator import QueueSimulator

EXIT = -1
"""Movement value meaning "leave the network here" (arrived)."""


@runtime_checkable
class TurnPolicy(Protocol):
    """Chooses the next movement for vehicles that reached a junction."""

    def decide(
        self, simulator: QueueSimulator, vehicles: Int[Tensor, " n"]
    ) -> Int[Tensor, " n"]:
        """Movement index for each vehicle, or `EXIT`.

        Args:
            simulator: read-only view of the current state.
            vehicles: vehicle slots that reached the end of their segment,
                ordered by arrival time, then slot.

        Returns:
            One movement per vehicle. It must start on the vehicle's segment,
            be legal (U-turns only at dead ends), and not enter a
            robotaxi-only segment for a private car.
        """
        ...
