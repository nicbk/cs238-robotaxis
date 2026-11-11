"""Settings of the queue simulator, as one frozen dataclass.

Each field cites its decision, or says it is a choice awaiting review. See
research/simulation/queue-simulator.md.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationConfig:
    """Everything that shapes how vehicles move."""

    # 1 s steps (author, 2026-11-04, queue-simulator.md decision 5).
    step_s: float = 1.0
    # 1,800 vehicles per hour per lane on green (author, 2026-11-04,
    # signal-timing.md decision 1; FHWA planning value).
    surface_saturation_flow_veh_per_h_per_lane: float = 1800.0
    # 7.5 m of segment per vehicle per lane (queue-simulator.md decision 1).
    jam_spacing_m: float = 7.5
    # Fixed signal plans (signal-timing.md decision 1).
    cycle_s: float = 60.0
    lost_time_per_phase_s: float = 4.0
    phase_min_s: float = 24.0  # interpretation, queue-simulator.md
    phase_max_s: float = 36.0  # interpretation, queue-simulator.md
    phase_axis_tolerance_deg: float = 45.0  # open question
    # Signal priority at tunnel portals (signal-timing.md decisions 2 and 4):
    # on in the tunnel scenario, off in the comparison without tunnels.
    portal_signal_priority: bool = True
    portal_priority_s: float = 10.0
    priority_cross_min_s: float = 20.0
    # All-way stop headways by number of occupied approaches 1, 2, 3, 4+
    # (stop-control.md, HCM 7 base values).
    all_way_headways_s: tuple[float, float, float, float] = (3.9, 4.7, 5.8, 7.0)
    # Two-way stop (critical headway, follow-up headway) per minor movement
    # (stop-control.md, HCM base values). U-turns use the left-turn values.
    two_way_left_s: tuple[float, float] = (7.1, 3.5)
    two_way_through_s: tuple[float, float] = (6.5, 4.0)
    two_way_right_s: tuple[float, float] = (6.2, 3.3)
    # Moving average of major-street flow at two-way stops (open question).
    major_flow_time_constant_s: float = 60.0
    # Segment travel-time estimate for routing (scripted-routing-and-trips.md;
    # open question).
    travel_estimate_time_constant_s: float = 300.0
    # A locked ring of full segments turns by one place once its segments have
    # had no departure for this long (simulation/rings.py; author, 2026-11-06,
    # queue-simulator.md decision 8). One signal cycle: the agent's choice,
    # after SUMO's advice not to break a block sooner. Awaiting review.
    ring_release_after_s: float = 60.0
    # Scenario seed: signal offsets draw from their own generator derived
    # from it (AGENTS.md, "An order you did not choose").
    seed: int = 0
