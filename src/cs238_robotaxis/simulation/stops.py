"""Stop-sign departure rules (research/scenario-and-data/stop-control.md)."""

from __future__ import annotations

import torch
from jaxtyping import Float, Int
from torch import Tensor

from cs238_robotaxis.network.road_network import Turn
from cs238_robotaxis.simulation.config import SimulationConfig


def two_way_headways(
    turn: Int[Tensor, " M"], config: SimulationConfig
) -> tuple[Float[Tensor, " M"], Float[Tensor, " M"]]:
    """(critical headway, follow-up headway) in seconds for each movement."""
    critical = torch.full(turn.shape, config.two_way_through_s[0], dtype=torch.float64)
    follow = torch.full(turn.shape, config.two_way_through_s[1], dtype=torch.float64)
    for turns, (tc, tf) in (
        ((int(Turn.LEFT), int(Turn.U_TURN)), config.two_way_left_s),
        ((int(Turn.RIGHT),), config.two_way_right_s),
    ):
        mask = torch.isin(turn, torch.tensor(turns))
        critical[mask] = tc
        follow[mask] = tf
    return critical, follow


def gap_acceptance_capacity_per_s(
    major_flow_veh_per_h: Float[Tensor, " n"],
    critical_s: Float[Tensor, " n"],
    follow_up_s: Float[Tensor, " n"],
) -> Float[Tensor, " n"]:
    """Minor-movement capacity at a two-way stop, vehicles per second.

    c = v exp(-v t_c / 3600) / (1 - exp(-v t_f / 3600)) vehicles per hour,
    with v the conflicting major flow. As v -> 0 this tends to 3600 / t_f:
    one vehicle per follow-up headway.
    """
    v = major_flow_veh_per_h
    small = v < 1e-6
    safe_v = torch.where(small, torch.ones_like(v), v)
    per_hour = (
        safe_v
        * torch.exp(-safe_v * critical_s / 3600.0)
        / (1.0 - torch.exp(-safe_v * follow_up_s / 3600.0))
    )
    per_hour = torch.where(small, 3600.0 / follow_up_s, per_hour)
    return per_hour / 3600.0


def all_way_headway_s(
    occupied_approaches: Int[Tensor, " n"], config: SimulationConfig
) -> Float[Tensor, " n"]:
    """Departure headway at an all-way stop, by occupied approaches (1-4+)."""
    table = torch.tensor(config.all_way_headways_s, dtype=torch.float64)
    index = torch.clamp(occupied_approaches, 1, len(table)) - 1
    return table[index]
