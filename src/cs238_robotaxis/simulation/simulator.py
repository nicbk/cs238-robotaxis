"""The batched road-segment queue simulator.

Design: research/simulation/queue-simulator.md. One `step()` advances every
vehicle by one time step, in this fixed order:

1. **Decisions.** Vehicles whose free travel time has elapsed reach the
   junction at the end of their segment. The policy chooses a movement for
   all of them at once (or `EXIT`); they join that movement's queue.
2. **Discharge.** Each movement's capacity this step is set by its segment's
   lanes, the share of the segment's waiting vehicles that are on it, and
   the junction's control (signal phase, two-way stop gap acceptance,
   all-way stop turn-taking). Departures are limited by the space left on
   each downstream segment, which is granted in a stated priority order.
   Departing vehicles start travelling on their next segment.
3. **Entry.** Vehicles waiting in the entry buffer join their segment if
   there is room, first come first served.

Vehicles live in "slots" of preallocated tensors; a slot is reused after its
vehicle leaves. `vehicle_uid` stays unique for the whole run.
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from enum import IntEnum
from typing import cast

import torch
from jaxtyping import Int
from torch import Tensor

from cs238_robotaxis.network.road_network import JunctionControl, RoadNetwork
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.grouping import (
    allocate_in_priority_order,
    rank_within_groups,
)
from cs238_robotaxis.simulation.network_tensors import NetworkTensors
from cs238_robotaxis.simulation.policy import EXIT, TurnPolicy
from cs238_robotaxis.simulation.rings import ring_release
from cs238_robotaxis.simulation.signal_plans import SignalPlans, build_signal_plans
from cs238_robotaxis.simulation.stops import (
    all_way_headway_s,
    gap_acceptance_capacity_per_s,
    two_way_headways,
)

_NEVER = -1.0e18
_LARGE = 2**62


class VehicleKind(IntEnum):
    """Who is driving."""

    CAR = 0  # a human's private car
    ROBOTAXI = 1


class VehicleState(IntEnum):
    """Where a vehicle slot is in its life."""

    FREE = 0  # unused slot
    ENTERING = 1  # in the entry buffer of `vehicle_segment`, not yet on it
    TRAVELLING = 2  # on `vehicle_segment`, before its end
    QUEUED = 3  # at the end of `vehicle_segment`, in `vehicle_movement`'s queue


class IllegalMoveError(ValueError):
    """A policy chose a movement the vehicle may not take."""


@dataclass(frozen=True)
class StepResult:
    """What happened in one step."""

    time_s: float  # the time at the start of the step
    exited_uid: Int[Tensor, " e"]  # vehicles that left the network
    decided: int  # vehicles that reached a junction
    discharged: int  # vehicles that moved onto their next segment
    entered: int  # vehicles admitted from the entry buffer


class QueueSimulator:
    """Holds the state of all vehicles and advances it step by step."""

    def __init__(
        self,
        network: RoadNetwork,
        config: SimulationConfig | None = None,
        initial_capacity: int = 1024,
    ) -> None:
        """Set up an empty network at time 0."""
        self.config = config or SimulationConfig()
        self.net = NetworkTensors.from_network(network, self.config)
        self.signals: SignalPlans = build_signal_plans(network, self.net, self.config)
        self._critical_s, self._follow_up_s = two_way_headways(
            self.net.movement_turn, self.config
        )
        self.time_s = 0.0
        self.step_index = 0

        n = initial_capacity
        self.vehicle_state = torch.zeros(n, dtype=torch.int64)
        self.vehicle_kind = torch.zeros(n, dtype=torch.int64)
        self.vehicle_segment = torch.full((n,), -1, dtype=torch.int64)
        self.vehicle_movement = torch.full((n,), -1, dtype=torch.int64)
        self.vehicle_order = torch.zeros(n, dtype=torch.int64)
        self.vehicle_ready_s = torch.zeros(n, dtype=torch.float64)
        self.vehicle_entered_s = torch.zeros(n, dtype=torch.float64)
        self.vehicle_uid = torch.full((n,), -1, dtype=torch.int64)
        # Free slot indices as a min-heap: new vehicles take the lowest free
        # slots, as a scan for FREE states would, without scanning every slot.
        self._free_slots: list[int] = list(range(n))

        net = self.net
        self._movement_credit = torch.zeros(net.num_movements, dtype=torch.float64)
        self._entry_credit = torch.zeros(net.num_segments, dtype=torch.float64)
        # All-way stops: when each approach may next release a vehicle.
        self._approach_free_at_s = torch.full(
            (net.num_segments,), _NEVER, dtype=torch.float64
        )
        self._major_flow_veh_per_h = torch.zeros(net.num_junctions, dtype=torch.float64)
        self._last_departure_s = torch.full(
            (net.num_segments,), _NEVER, dtype=torch.float64
        )
        self._last_entry_s = torch.full(
            (net.num_segments,), _NEVER, dtype=torch.float64
        )

        # Static masks per movement for the junction rules.
        from_seg = net.movement_from
        junction = net.segment_to[from_seg]
        control = net.junction_control[junction]
        stopped = net.segment_stop[from_seg]
        self._movement_junction = junction
        self._movement_signalled = self.signals.segment_signal[from_seg] >= 0
        self._movement_two_way_minor = (
            control == int(JunctionControl.TWO_WAY_STOP)
        ) & stopped
        self._movement_two_way_major = (
            control == int(JunctionControl.TWO_WAY_STOP)
        ) & ~stopped
        self._movement_all_way = (
            control == int(JunctionControl.ALL_WAY_STOP)
        ) & stopped
        self._segment_all_way = (
            net.junction_control[net.segment_to] == int(JunctionControl.ALL_WAY_STOP)
        ) & net.segment_stop

        # Current travel time per segment, seconds (scripted-routing-and-trips.md):
        # read by routing policies.
        self.segment_travel_estimate_s = net.segment_travel_time_s.clone()
        self.last_departed_segment = torch.zeros(0, dtype=torch.int64)
        self.last_departed_duration_s = torch.zeros(0, dtype=torch.float64)

        self._next_order = 0
        self._next_uid = 0
        self.total_added = 0
        self.total_exited = 0
        self.ring_releases = 0  # vehicles moved by ring release (rings.py)

    # ----------------------------------------------------------------- vehicles

    def add_vehicles(
        self, segments: Int[Tensor, " n"], kinds: Int[Tensor, " n"]
    ) -> Int[Tensor, " n"]:
        """Put new vehicles in the entry buffer of `segments`; return their slots.

        They join the segment at its start, first come first served, once it
        has room (in step 3 of the next `step()`).

        Raises:
            IllegalMoveError: if a private car is placed on a robotaxi-only
                segment.
        """
        segments = segments.to(torch.int64)
        kinds = kinds.to(torch.int64)
        car_on_robotaxi_only = self.net.segment_robotaxi_only[segments] & (
            kinds != int(VehicleKind.ROBOTAXI)
        )
        if bool(car_on_robotaxi_only.any()):
            raise IllegalMoveError("private cars cannot enter tunnels or ramps")
        slots = self._allocate_slots(len(segments))
        count = len(slots)
        self.vehicle_state[slots] = int(VehicleState.ENTERING)
        self.vehicle_kind[slots] = kinds
        self.vehicle_segment[slots] = segments
        self.vehicle_movement[slots] = -1
        self.vehicle_order[slots] = torch.arange(
            self._next_order, self._next_order + count
        )
        self.vehicle_uid[slots] = torch.arange(self._next_uid, self._next_uid + count)
        self._next_order += count
        self._next_uid += count
        self.total_added += count
        return slots

    def count(self, state: VehicleState) -> int:
        """Number of vehicles in `state`."""
        return int(torch.count_nonzero(self.vehicle_state == int(state)))

    # --------------------------------------------------------------------- step

    def step(self, policy: TurnPolicy) -> StepResult:
        """Advance one time step. See the module docstring for the order."""
        t = self.time_s
        exited_uid, decided = self._decide(policy, t)
        discharged = self._discharge(t)
        entered = self._enter(t)
        self.time_s = t + self.config.step_s
        self.step_index += 1
        return StepResult(t, exited_uid, decided, discharged, entered)

    def _decide(self, policy: TurnPolicy, t: float) -> tuple[Tensor, int]:
        state = self.vehicle_state
        arrived = torch.nonzero(
            (state == int(VehicleState.TRAVELLING)) & (self.vehicle_ready_s <= t)
        ).flatten()
        if len(arrived) == 0:
            return torch.zeros(0, dtype=torch.int64), 0
        # Order of arrival this step: by arrival time, ties by slot.
        arrived = arrived[torch.argsort(self.vehicle_ready_s[arrived], stable=True)]
        moves = policy.decide(self, arrived).to(torch.int64)
        if moves.shape != arrived.shape:
            raise IllegalMoveError(
                f"policy returned {moves.shape} moves for {arrived.shape} vehicles"
            )

        leaving = moves == EXIT
        staying = ~leaving
        self._validate(arrived[staying], moves[staying])

        exited_slots = arrived[leaving]
        exited_uid = self.vehicle_uid[exited_slots].clone()
        self._free(exited_slots)
        self.total_exited += len(exited_slots)

        joining = arrived[staying]
        self.vehicle_state[joining] = int(VehicleState.QUEUED)
        self.vehicle_movement[joining] = moves[staying]
        self.vehicle_order[joining] = torch.arange(
            self._next_order, self._next_order + len(joining)
        )
        self._next_order += len(joining)
        return exited_uid, len(arrived)

    def _validate(self, slots: Tensor, moves: Tensor) -> None:
        net = self.net
        if bool(((moves < 0) | (moves >= net.num_movements)).any()):
            raise IllegalMoveError("movement index out of range")
        wrong_segment = net.movement_from[moves] != self.vehicle_segment[slots]
        if bool(wrong_segment.any()):
            raise IllegalMoveError("movement does not start on the vehicle's segment")
        if bool((~net.movement_legal[moves]).any()):
            raise IllegalMoveError("U-turns are only allowed at dead ends")
        car_into_tunnel = net.segment_robotaxi_only[net.movement_to[moves]] & (
            self.vehicle_kind[slots] != int(VehicleKind.ROBOTAXI)
        )
        if bool(car_into_tunnel.any()):
            raise IllegalMoveError("private cars cannot enter tunnels or ramps")

    def _discharge(self, t: float) -> int:
        net = self.net
        dt = self.config.step_s
        queued = torch.nonzero(self.vehicle_state == int(VehicleState.QUEUED)).flatten()
        queued_movement = self.vehicle_movement[queued]
        from_seg = net.movement_from
        waiting = torch.bincount(queued_movement, minlength=net.num_movements)
        waiting_on_segment = torch.bincount(
            from_seg[queued_movement], minlength=net.num_segments
        )

        # Capacity per movement this step.
        share = waiting.to(torch.float64) / torch.clamp(
            waiting_on_segment[from_seg], min=1
        )
        rate = net.segment_rate_per_s[from_seg] * share
        green = self.signals.green(t)[from_seg]
        rate = torch.where(
            self._movement_signalled & ~green, torch.zeros_like(rate), rate
        )
        gap_rate = gap_acceptance_capacity_per_s(
            self._major_flow_veh_per_h[self._movement_junction],
            self._critical_s,
            self._follow_up_s,
        )
        rate = torch.where(
            self._movement_two_way_minor, torch.minimum(rate, gap_rate), rate
        )
        rate = torch.where(self._movement_all_way, torch.zeros_like(rate), rate)
        # Credit accrues only while the movement may move: a red light or an
        # empty queue resets it, so capacity is never carried into a red. A
        # queue that starts (credit 0) gets the capacity built up since its
        # segment's last departure, at most one vehicle: a lone vehicle at a
        # free stop line goes at once, while steady arrivals are still held
        # to the segment's rate.
        accruing = (waiting > 0) & (rate > 0)
        since_last = t - self._last_departure_s[from_seg]
        starting = torch.clamp(since_last * rate, max=1.0)
        grown = torch.where(
            self._movement_credit > 0, self._movement_credit + rate * dt, starting
        )
        credit = torch.where(accruing, grown, torch.zeros_like(rate))
        want = torch.minimum(torch.floor(credit).to(torch.int64), waiting)

        on_network = (self.vehicle_state == int(VehicleState.TRAVELLING)) | (
            self.vehicle_state == int(VehicleState.QUEUED)
        )
        occupancy = torch.bincount(
            self.vehicle_segment[on_network], minlength=net.num_segments
        )
        space = torch.clamp(net.segment_storage - occupancy, min=0)

        # All-way stops: one departure per free junction, approaches in turn.
        head_slot = self._queue_heads(queued)
        chosen_segment, headway = self._all_way_choice(
            t, waiting_on_segment, head_slot, space
        )
        if len(chosen_segment) > 0:
            want = want.clone()
            want[self.vehicle_movement[head_slot[chosen_segment]]] += 1

        # Room downstream, granted tunnel-through first, then in rotating order.
        items = torch.nonzero(want > 0).flatten()
        target = net.movement_to[items]
        demand_on_target = torch.zeros(net.num_segments, dtype=torch.int64)
        demand_on_target.index_add_(0, target, want[items])
        # Entry capacity works like discharge credit (see above), with the
        # time since the segment last admitted a vehicle.
        entry_start = torch.clamp(
            (t - self._last_entry_s) * net.segment_rate_per_s, max=1.0
        )
        entry_grown = torch.where(
            self._entry_credit > 0,
            self._entry_credit + net.segment_rate_per_s * dt,
            entry_start,
        )
        entry_credit = torch.where(
            demand_on_target > 0, entry_grown, torch.zeros_like(self._entry_credit)
        )
        capacity = torch.minimum(space, torch.floor(entry_credit).to(torch.int64))
        rotation = torch.remainder(items + self.step_index, net.num_movements)
        tunnel_first = torch.where(net.movement_tunnel_through[items], 0, 1)
        priority = tunnel_first * net.num_movements + rotation
        granted_items = allocate_in_priority_order(
            target, priority, want[items], capacity
        )
        granted = torch.zeros(net.num_movements, dtype=torch.int64)
        granted[items] = granted_items

        # Locked rings turn by one place once idle for a signal cycle
        # (simulation/rings.py).
        rank = rank_within_groups(queued_movement, self.vehicle_order[queued])
        heads = queued[rank == 0]
        head_movement = self.vehicle_movement[heads]
        released = ring_release(
            net.num_segments,
            head_movement,
            net.movement_from,
            net.movement_to,
            blocked=(granted[head_movement] == 0)
            & (space[net.movement_to[head_movement]] == 0)
            & ~(self._movement_signalled[head_movement] & ~green[head_movement]),
            idle_s=t - self._last_departure_s[net.movement_from[head_movement]],
            release_after_s=self.config.ring_release_after_s,
        )
        granted[released] += 1
        self.ring_releases += len(released)

        # Move the earliest-queued vehicles of each movement.
        moving = queued[rank < granted[queued_movement]]
        self._update_travel_estimates(t, queued, moving)
        new_segment = net.movement_to[self.vehicle_movement[moving]]
        self.vehicle_segment[moving] = new_segment
        self.vehicle_movement[moving] = -1
        self.vehicle_state[moving] = int(VehicleState.TRAVELLING)
        self.vehicle_entered_s[moving] = t
        self.vehicle_ready_s[moving] = t + net.segment_travel_time_s[new_segment]

        self._movement_credit = torch.clamp(credit - granted, min=0.0)
        departed_from = net.movement_from[torch.nonzero(granted).flatten()]
        self._last_departure_s[departed_from] = t
        self._last_entry_s[target[granted_items > 0]] = t
        used = torch.zeros(net.num_segments, dtype=torch.float64)
        used.index_add_(0, target, granted_items.to(torch.float64))
        self._entry_credit = torch.clamp(entry_credit - used, min=0.0)

        if len(chosen_segment) > 0:
            moved_from = torch.zeros(net.num_segments, dtype=torch.bool)
            moved_from[net.movement_from[torch.nonzero(granted).flatten()]] = True
            released = moved_from[chosen_segment]
            self._approach_free_at_s[chosen_segment[released]] = t + headway[released]
        self._update_major_flow(granted)
        return len(moving)

    def _queue_heads(self, queued: Tensor) -> Int[Tensor, " S"]:
        """Slot of the first-queued vehicle on each segment, -1 if none."""
        net = self.net
        segment = self.vehicle_segment[queued]
        order = self.vehicle_order[queued]
        head_order = torch.full((net.num_segments,), _LARGE, dtype=torch.int64)
        head_order.scatter_reduce_(0, segment, order, reduce="amin")
        is_head = order == head_order[segment]
        head_slot = torch.full((net.num_segments,), -1, dtype=torch.int64)
        head_slot[segment[is_head]] = queued[is_head]
        return head_slot

    def _all_way_choice(
        self,
        t: float,
        waiting_on_segment: Int[Tensor, " S"],
        head_slot: Int[Tensor, " S"],
        space: Int[Tensor, " S"],
    ) -> tuple[Tensor, Tensor]:
        """All-way stop approaches that release a vehicle now, and their headway.

        Each approach releases its first vehicle when its own headway has
        passed (HCM departure headways are per lane on each approach), so a
        four-way stop with every approach busy passes four vehicles per
        7.0 s, not one (author, 2026-11-05; research/simulation/
        queue-simulator.md, decision 6). The headway is 3.9, 4.7, 5.8 or 7.0
        s when 1, 2, 3 or 4+ approaches of the junction have waiting
        vehicles. An approach whose first vehicle cannot move (its next
        segment is full) releases nothing and holds up no other approach.
        """
        net = self.net
        occupied_approach = self._segment_all_way & (waiting_on_segment > 0)
        head_target = net.movement_to[self.vehicle_movement[head_slot.clamp(min=0)]]
        can_move = (head_slot >= 0) & (space[head_target] > 0)
        ready = occupied_approach & can_move & (self._approach_free_at_s <= t)
        chosen = torch.nonzero(ready).flatten()
        if len(chosen) == 0:
            return chosen, torch.zeros(0, dtype=torch.float64)
        occupied = torch.bincount(
            net.segment_to[occupied_approach], minlength=net.num_junctions
        )
        headway = all_way_headway_s(occupied[net.segment_to[chosen]], self.config)
        return chosen, headway

    def _update_travel_estimates(
        self, t: float, queued: Tensor, moving: Tensor
    ) -> None:
        """Move each segment's travel-time estimate towards what vehicles see.

        Rules (research/learning-methods/scripted-routing-and-trips.md): with
        departures, towards their mean time on the segment; with a queue and
        no departures, at least the oldest queued vehicle's time so far;
        otherwise back towards free flow. Time constant
        `config.travel_estimate_time_constant_s`.
        """
        net = self.net
        alpha = 1.0 - math.exp(
            -self.config.step_s / self.config.travel_estimate_time_constant_s
        )
        estimate = self.segment_travel_estimate_s
        departed_segment = self.vehicle_segment[moving]
        observed = t - self.vehicle_entered_s[moving]
        # Kept for measurement: which segments vehicles left this step, and
        # how long each spent on it (s), including queueing.
        self.last_departed_segment = departed_segment
        self.last_departed_duration_s = observed
        count = torch.bincount(departed_segment, minlength=net.num_segments)
        total = torch.zeros(net.num_segments, dtype=torch.float64)
        total.index_add_(0, departed_segment, observed)
        mean = total / torch.clamp(count, min=1)
        oldest = torch.zeros(net.num_segments, dtype=torch.float64)
        oldest.scatter_reduce_(
            0,
            self.vehicle_segment[queued],
            t - self.vehicle_entered_s[queued],
            reduce="amax",
        )
        has_queue = torch.zeros(net.num_segments, dtype=torch.bool)
        has_queue[self.vehicle_segment[queued]] = True
        towards = torch.where(count > 0, mean, net.segment_travel_time_s)
        updated = estimate + alpha * (towards - estimate)
        stuck = has_queue & (count == 0)
        updated = torch.where(stuck, torch.maximum(estimate, oldest), updated)
        self.segment_travel_estimate_s = torch.maximum(
            updated, net.segment_travel_time_s
        )

    def _update_major_flow(self, granted: Tensor) -> None:
        """Moving average of major-street discharges at two-way stops (veh/h)."""
        major = torch.zeros(self.net.num_junctions, dtype=torch.float64)
        mask = self._movement_two_way_major
        major.index_add_(
            0, self._movement_junction[mask], granted[mask].to(torch.float64)
        )
        rate = major / self.config.step_s * 3600.0
        alpha = self.config.step_s / self.config.major_flow_time_constant_s
        self._major_flow_veh_per_h += alpha * (rate - self._major_flow_veh_per_h)

    def _enter(self, t: float) -> int:
        net = self.net
        entering = torch.nonzero(
            self.vehicle_state == int(VehicleState.ENTERING)
        ).flatten()
        if len(entering) == 0:
            return 0
        on_network = (self.vehicle_state == int(VehicleState.TRAVELLING)) | (
            self.vehicle_state == int(VehicleState.QUEUED)
        )
        occupancy = torch.bincount(
            self.vehicle_segment[on_network], minlength=net.num_segments
        )
        space = torch.clamp(net.segment_storage - occupancy, min=0)
        segment = self.vehicle_segment[entering]
        rank = rank_within_groups(segment, self.vehicle_order[entering])
        admitted = entering[rank < space[segment]]
        self.vehicle_state[admitted] = int(VehicleState.TRAVELLING)
        self.vehicle_entered_s[admitted] = t
        self.vehicle_ready_s[admitted] = (
            t + net.segment_travel_time_s[self.vehicle_segment[admitted]]
        )
        return len(admitted)

    # -------------------------------------------------------------------- slots

    def _allocate_slots(self, count: int) -> Tensor:
        """The `count` lowest free slots, in increasing order."""
        if len(self._free_slots) < count:
            self._grow(
                max(2 * len(self.vehicle_state), len(self.vehicle_state) + count)
            )
        slots = [heapq.heappop(self._free_slots) for _ in range(count)]
        return torch.tensor(slots, dtype=torch.int64)

    def _grow(self, capacity: int) -> None:
        extra = capacity - len(self.vehicle_state)
        # Every new index is larger than any in the heap, so appending them
        # keeps it a valid min-heap.
        self._free_slots.extend(range(len(self.vehicle_state), capacity))

        def extend(tensor: Tensor, fill: float) -> Tensor:
            return torch.cat([tensor, torch.full((extra,), fill, dtype=tensor.dtype)])

        self.vehicle_state = extend(self.vehicle_state, int(VehicleState.FREE))
        self.vehicle_kind = extend(self.vehicle_kind, 0)
        self.vehicle_segment = extend(self.vehicle_segment, -1)
        self.vehicle_movement = extend(self.vehicle_movement, -1)
        self.vehicle_order = extend(self.vehicle_order, 0)
        self.vehicle_ready_s = extend(self.vehicle_ready_s, 0.0)
        self.vehicle_entered_s = extend(self.vehicle_entered_s, 0.0)
        self.vehicle_uid = extend(self.vehicle_uid, -1)

    def _free(self, slots: Tensor) -> None:
        freed = cast(list[int], slots.tolist())  # pyright: ignore[reportUnknownMemberType]
        for slot in freed:
            heapq.heappush(self._free_slots, slot)
        self.vehicle_state[slots] = int(VehicleState.FREE)
        self.vehicle_segment[slots] = -1
        self.vehicle_movement[slots] = -1
        self.vehicle_uid[slots] = -1
