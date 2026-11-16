"""One simulated day with the scripted robotaxi and human policies.

Decided rules: research/learning-methods/scripted-robotaxi-policy.md,
scripted-human-policy.md and scripted-routing-and-trips.md (the last also
lists the agent's interpretations used here). Each step, in this order:

1. refresh the routing tables if `refresh_s` has passed;
2. sample the step's requests and snap them to junctions;
3. assign robotaxis to waiting humans, longest waiting first; each human
   accepts if the quoted ETA is within their patience, otherwise drives;
   a human for whom no robotaxi is free drives at once (author,
   2026-11-05: "they should decide to drive immediately if no car is
   free");
4. humans whose robotaxi's ETA has risen above their patience cancel and
   drive (no human is left waiting for an assignment: see 3);
5. advance the simulator, which asks `decide` for the next turn of every
   vehicle that reached a junction (and handles pickups and drop-offs).
"""

from __future__ import annotations

# scipy ships no type stubs; only these checks are relaxed, in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportAttributeAccessIssue=false
# pyright: reportUnknownArgumentType=false
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum

import numpy as np
import pandas as pd
import torch
from torch import Tensor

from cs238_robotaxis.demand.model import DemandModel
from cs238_robotaxis.demand.sampler import DemandSampler, Requests
from cs238_robotaxis.network.road_network import JunctionKind, RoadNetwork, SegmentKind
from cs238_robotaxis.policies.routing import RoutingTables
from cs238_robotaxis.policies.trips import TripLedger, TripMode
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.policy import EXIT
from cs238_robotaxis.simulation.simulator import (
    QueueSimulator,
    VehicleKind,
    VehicleState,
)

# Requests are drawn this far ahead so their route rows can be computed
# early, on the worker processes (routing.py).
LOOKAHEAD_S = 60.0


class TaxiState(IntEnum):
    """What a robotaxi is doing."""

    DEPOT = 0  # idle in a depot, off the road
    TO_PICKUP = 1  # committed to a passenger
    CARRYING = 2
    TO_DEPOT = 3  # free: heading to the nearest depot, can be assigned


@dataclass(frozen=True)
class DayConfig:
    """Settings of a scripted day."""

    fleet_size: int = 5_700  # author, 2026-11-04 (fleet-size.md)
    patience_s: float = 600.0  # author, 2026-11-04 (scripted-human-policy.md)
    refresh_s: float = 300.0  # author, 2026-11-05 (scripted-routing-and-trips.md)
    day_s: float = 86_400.0  # requests are sampled over one day
    finish_s: float = 7_200.0  # then trips get at most 2 h to finish (metrics.md)
    routing_workers: int = 4
    depot_split_samples: int = 100_000
    seed: int = 0  # scenario seed: the depot split
    robotaxis: bool = True  # False: setup H, every human drives
    # True: after the requests stop, the run also waits for every robotaxi
    # to be back in a depot (whole days). False: it ends when every trip
    # has finished (training and evaluation windows, snapshot.py).
    wait_for_depots: bool = True


@dataclass
class DayResult:
    """What one day produced."""

    trips: pd.DataFrame
    wall_clock_s: float
    routing_refreshes: int
    routing_wall_clock_s: float
    end_time_s: float
    status: str  # "complete" or "timeout"


class ScriptedDay:
    """Runs the simulator, demand and scripted policies together."""

    def __init__(
        self,
        network: RoadNetwork,
        demand: DemandModel,
        day_seed: int,
        sim_config: SimulationConfig | None = None,
        config: DayConfig | None = None,
    ) -> None:
        """Set up the day at 3:00 a.m. with every robotaxi in a depot."""
        from scipy.spatial import cKDTree

        self.config = config or DayConfig()
        self.sim = QueueSimulator(network, sim_config, initial_capacity=1 << 17)
        self.net = self.sim.net
        self.routing = RoutingTables(self.net, self.config.routing_workers)
        self.sampler = DemandSampler(demand, day_seed)
        self.ledger = TripLedger()

        surface = np.flatnonzero(network.junction_kind == int(JunctionKind.SURFACE))
        self._surface_junctions = surface
        self._junction_xy = np.stack(
            [network.junction_x_m, network.junction_y_m], axis=1
        )
        self._surface_tree = cKDTree(self._junction_xy[surface])

        self._depot_junction = network.depot_junction.astype(np.int64)
        depot_xy = self._junction_xy[self._depot_junction]
        _, nearest = cKDTree(depot_xy).query(self._junction_xy)
        self._nearest_depot_of_junction = np.asarray(nearest, dtype=np.int64)
        self._is_tunnel_segment = (
            self.net.segment_kind == int(SegmentKind.TUNNEL)
        ).numpy()

        fleet = self.config.fleet_size if self.config.robotaxis else 0
        split = depot_split(
            demand, depot_xy, fleet, self.config.depot_split_samples, self.config.seed
        )
        self.taxi_state = np.full(fleet, int(TaxiState.DEPOT), dtype=np.int64)
        self.taxi_depot = np.repeat(np.arange(len(split)), split)
        self.taxi_slot = np.full(fleet, -1, dtype=np.int64)
        self.taxi_trip = np.full(fleet, -1, dtype=np.int64)
        self.taxi_target = np.full(fleet, -1, dtype=np.int64)
        self._idle: list[list[int]] = [
            [int(k) for k in np.flatnonzero(self.taxi_depot == d)]
            for d in range(len(split))
        ]
        self.depot_initial = split

        self._slot_taxi = np.full(len(self.sim.vehicle_state), -1, dtype=np.int64)
        self._slot_trip = np.full(len(self.sim.vehicle_state), -1, dtype=np.int64)
        self._pending: list[
            int
        ] = []  # trips waiting for an assignment, in request order
        self.refreshes = 0
        self.routing_wall_s = 0.0
        # Requests drawn ahead (time, requests, origin and destination
        # junctions), the next time to draw, and how far rows are prefetched.
        self._upcoming: deque[tuple[float, Requests, np.ndarray, np.ndarray]] = deque()
        self._next_sample_s = 0.0
        self._prefetched_until = -np.inf
        # The estimates the routing tables were last refreshed from, so that
        # a snapshot can rebuild identical tables on resume (snapshot.py).
        self.refresh_estimate_s = self.sim.segment_travel_estimate_s.clone()

    def resumed(self) -> None:
        """Called after a snapshot is loaded into this class (snapshot.load).

        The scripted day has nothing to add; subclasses set up their own
        state here, since a snapshot holds only the scripted day's.
        """

    # --------------------------------------------------------------------- run

    def run(
        self,
        progress: bool = False,
        on_step: Callable[[ScriptedDay], None] | None = None,
        wall_limit_s: float | None = None,
    ) -> DayResult:
        """Simulate the day, then let trips finish; return the ledger and timings.

        Args:
            progress: print a progress line every minute of wall clock.
            on_step: called after every step (for measurements).
            wall_limit_s: hard stop. The run ends when this much wall clock
                has passed, with status "timeout" (AGENTS.md, "Every paid job
                has a hard stop"; applied to free runs too).
        """
        started = time.time()
        end = self.config.day_s + self.config.finish_s
        status = "complete"
        last_report = started
        try:
            while self.sim.time_s < end:
                # After the requests stop, run until every trip has ended and
                # every robotaxi is back in a depot (at most `finish_s` more).
                if (
                    self.sim.time_s >= self.config.day_s
                    and self._active_trips() == 0
                    and (
                        not self.config.wait_for_depots
                        or bool((self.taxi_state == int(TaxiState.DEPOT)).all())
                    )
                ):
                    break
                if wall_limit_s is not None and time.time() - started > wall_limit_s:
                    status = "timeout"
                    break
                self.step()
                if on_step is not None:
                    on_step(self)
                if progress and time.time() - last_report > 60:
                    last_report = time.time()
                    print(self.progress_line(started), flush=True)
        finally:
            self.routing.close()
        return DayResult(
            trips=self.ledger.frame(),
            wall_clock_s=time.time() - started,
            routing_refreshes=self.refreshes,
            routing_wall_clock_s=self.routing_wall_s + self.routing.compute_wall_s,
            end_time_s=self.sim.time_s,
            status=status,
        )

    def progress_line(self, started: float) -> str:
        """One line of progress for long runs."""
        on = self.sim.count(VehicleState.TRAVELLING) + self.sim.count(
            VehicleState.QUEUED
        )
        return (
            f"sim {self.sim.time_s / 3600:5.2f} h | "
            f"wall {time.time() - started:6.0f} s | "
            f"trips {len(self.ledger):8d} | on road {on:6d} | "
            f"pending {len(self._pending):5d} | "
            f"routing {self.routing_wall_s + self.routing.compute_wall_s:5.0f} s"
        )

    def step(self) -> None:
        """Advance one step (see the module docstring for the order)."""
        t = self.sim.time_s
        if t - self.routing.refreshed_at_s >= self.config.refresh_s:
            began = time.time()
            self.refresh_estimate_s = self.sim.segment_travel_estimate_s.clone()
            self.routing.refresh(
                self.refresh_estimate_s, t, self._destinations_on_road()
            )
            self.routing_wall_s += time.time() - began
            self.refreshes += 1
            self._prefetched_until = t  # upcoming rows again, from the new snapshot
        self._sample_ahead(t)
        if t < self.config.day_s:
            self._new_requests(t)
        if self.config.robotaxis:
            self._assign(t)
            self._cancel_slow_pickups(t)
        self.sim.step(self)

    def _destinations_on_road(self) -> dict[str, np.ndarray]:
        """Destination junctions of every vehicle on the road, per route table.

        Each will need its route row at its next junction, so the routing
        tables compute these rows ahead (routing.py, refresh).
        """
        car_trips = self._slot_trip[self._slot_trip >= 0]
        on_road = self.taxi_slot >= 0
        return {
            "car": self.ledger.column("destination_junction")[car_trips],
            "robotaxi": self.taxi_target[on_road & (self.taxi_target >= 0)],
        }

    def _active_trips(self) -> int:
        mode = self.ledger.column("mode")
        arrival = self.ledger.column("arrival_s")
        return int(np.count_nonzero((arrival < 0) & (mode != int(TripMode.NO_TRAVEL))))

    # ---------------------------------------------------------------- requests

    def _sample_ahead(self, t: float) -> None:
        """Draw requests up to `LOOKAHEAD_S` ahead; prefetch their route rows.

        The sampler depends only on the clock and its own generator, so
        drawing a step's requests early gives the same requests: steps are
        drawn once each, in order, at the same times the simulator reaches
        (each time is the previous plus the step, as in the simulator). Rows
        are prefetched only up to the next refresh, so every row comes from
        the snapshot it will be read under.
        """
        step_s = self.sim.config.step_s
        horizon = min(t + LOOKAHEAD_S, self.config.day_s)
        while self._next_sample_s < horizon:
            at = self._next_sample_s
            requests = self.sampler.step(at, step_s)
            if len(requests.period):
                origin = self._snap(requests.origin_xy_m.numpy())
                destination = self._snap(requests.destination_xy_m.numpy())
            else:
                origin = destination = np.zeros(0, dtype=np.int64)
            self._upcoming.append((at, requests, origin, destination))
            self._next_sample_s = at + step_s
        until = self.routing.refreshed_at_s + self.config.refresh_s
        for at, _, origin, destination in self._upcoming:
            if at < self._prefetched_until or len(origin) == 0:
                continue
            if at >= until:
                break
            self.routing.prefetch(destination, robotaxi=False)
            if self.config.robotaxis:
                self.routing.prefetch(np.concatenate([origin, destination]), True)
        self._prefetched_until = max(self._prefetched_until, min(horizon, until))

    def _new_requests(self, t: float) -> None:
        at, requests, origin, destination = self._upcoming.popleft()
        if at != t:  # the lookahead must replay the simulator's clock exactly
            raise RuntimeError(f"requests drawn for {at} s used at {t} s")
        n = len(requests.period)
        if n == 0:
            return
        ids = self.ledger.add(
            {
                "request_s": np.full(n, t),
                "origin_junction": origin,
                "destination_junction": destination,
                "origin_district": requests.origin_district.numpy(),
                "destination_district": requests.destination_district.numpy(),
                "period": requests.period.numpy(),
            }
        )
        same = origin == destination
        if same.any():
            self.ledger.set("mode", ids[same], int(TripMode.NO_TRAVEL))
            self.ledger.set("arrival_s", ids[same], t)
        if self.config.robotaxis:
            self._pending.extend(int(i) for i in ids[~same])
        else:
            self._start_cars(ids[~same], t)

    def _snap(self, xy: np.ndarray) -> np.ndarray:
        _, index = self._surface_tree.query(xy)
        return self._surface_junctions[np.asarray(index, dtype=np.int64)]

    # -------------------------------------------------------------- assignment

    def _taxi_position(
        self, taxis: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Each on-road robotaxi's segment, the junction ahead, and time to it (s)."""
        slots = torch.as_tensor(self.taxi_slot[taxis])
        segment = self.sim.vehicle_segment[slots]
        junction = self.net.segment_to[segment].numpy()
        state = self.sim.vehicle_state[slots]
        left = torch.clamp(self.sim.vehicle_ready_s[slots] - self.sim.time_s, min=0.0)
        entering = state == int(VehicleState.ENTERING)
        left = torch.where(entering, self.net.segment_travel_time_s[segment], left)
        left = torch.where(
            state == int(VehicleState.QUEUED), torch.zeros_like(left), left
        )
        return segment.numpy(), junction, left.numpy()

    def _assign(self, t: float) -> None:
        if not self._pending:
            return
        free = np.flatnonzero(
            (self.taxi_state == int(TaxiState.TO_DEPOT)) & (self.taxi_slot >= 0)
        )
        idle_depots = [d for d, idle in enumerate(self._idle) if idle]
        if len(free) == 0 and not idle_depots:
            self._drive_now(np.array(self._pending, dtype=np.int64), t)
            return
        empty = (np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0))
        free_segment, free_junction, free_left = (
            self._taxi_position(free) if len(free) else empty
        )
        free_xy = self._junction_xy[free_junction]
        used = np.zeros(len(free), dtype=bool)
        origin_col = self.ledger.column("origin_junction")
        dest_col = self.ledger.column("destination_junction")
        served: list[int] = []
        for trip in self._pending:
            idle_depots = [d for d, idle in enumerate(self._idle) if idle]
            if used.all() and not idle_depots:
                break
            origin = int(origin_col[trip])
            here = self._junction_xy[origin]
            best_taxi, taxi_distance = -1, np.inf
            if not used.all():
                distance = np.where(used, np.inf, np.hypot(*(free_xy - here).T))
                best_taxi = int(np.argmin(distance))
                taxi_distance = float(distance[best_taxi])
            best_depot, depot_distance = -1, np.inf
            if idle_depots:
                d_xy = self._junction_xy[self._depot_junction[idle_depots]]
                d_dist = np.hypot(*(d_xy - here).T)
                k = int(np.argmin(d_dist))
                best_depot, depot_distance = idle_depots[k], float(d_dist[k])
            target = torch.tensor([origin])
            estimate = self.sim.segment_travel_estimate_s
            if depot_distance < taxi_distance:
                start = int(self._depot_junction[best_depot])
                eta = float(
                    self.routing.time_from_junction(
                        torch.tensor([start]), target, True, estimate
                    )[0]
                )
            else:
                start = int(free_junction[best_taxi])
                ahead = self.routing.time_from_segment_end(
                    torch.tensor([int(free_segment[best_taxi])]), target, True
                )
                eta = float(free_left[best_taxi] + ahead[0])
            served.append(trip)
            self.ledger.set("assigned_s", np.array([trip]), t)
            self.ledger.set("quoted_eta_s", np.array([trip]), eta)
            if eta > self.config.patience_s:
                self.ledger.set("denied", np.array([trip]), 1)
                self._start_cars(np.array([trip]), t)
                continue
            if depot_distance < taxi_distance:
                taxi = self._idle[best_depot].pop()
                self._commit(
                    taxi, trip, origin, int(dest_col[trip]), t, from_depot=start
                )
            else:
                used[best_taxi] = True
                taxi = int(free[best_taxi])
                self._commit(
                    taxi, trip, origin, int(dest_col[trip]), t, from_depot=None
                )
        done = set(served)
        self._drive_now(
            np.array([i for i in self._pending if i not in done], dtype=np.int64), t
        )

    def _drive_now(self, trips: np.ndarray, t: float) -> None:
        """Humans for whom no robotaxi is free: they drive at once.

        No assignment happens and nothing is quoted; `no_robotaxi_free` marks
        them in the ledger. Leaves no human waiting for an assignment.
        """
        self._pending = []
        if len(trips) == 0:
            return
        self.ledger.set("no_robotaxi_free", trips, 1)
        self._start_cars(trips, t)

    def _commit(
        self,
        taxi: int,
        trip: int,
        origin: int,
        dest: int,
        t: float,
        from_depot: int | None,
    ) -> None:
        self.ledger.set("robotaxi", np.array([trip]), taxi)
        self.taxi_trip[taxi] = trip
        self.taxi_state[taxi] = int(TaxiState.TO_PICKUP)
        self.taxi_target[taxi] = origin
        if from_depot is None:
            return
        target = origin
        if from_depot == origin:  # the passenger is at the depot: board at once
            self._board(np.array([taxi]), t)
            target = dest
        segment = self.routing.first_segment(
            torch.tensor([from_depot]),
            torch.tensor([target]),
            torch.tensor([True]),
            self.sim.segment_travel_estimate_s,
        )
        slot = self._add(segment, int(VehicleKind.ROBOTAXI))
        self.taxi_slot[taxi] = int(slot[0])
        self._slot_taxi[slot] = taxi

    def _after_dropoff(self, taxis: np.ndarray, at: np.ndarray, t: float) -> None:
        """Robotaxis that just dropped off at junctions `at`: head for a depot.

        Free again, they can be assigned on the way (TO_DEPOT). A subclass
        may instead send some straight to a passenger queued on them
        (predictive_dispatch.py).
        """
        del t  # used by subclasses
        self.taxi_trip[taxis] = -1
        self.taxi_state[taxis] = int(TaxiState.TO_DEPOT)
        self.taxi_target[taxis] = self._depot_junction[
            self._nearest_depot_of_junction[at]
        ]

    def _board(self, taxis: np.ndarray, t: float) -> None:
        trips = self.taxi_trip[taxis]
        self.ledger.set("pickup_s", trips, t)
        self.ledger.set("mode", trips, int(TripMode.ROBOTAXI))
        self.taxi_state[taxis] = int(TaxiState.CARRYING)
        self.taxi_target[taxis] = self.ledger.column("destination_junction")[trips]

    def _cancel_slow_pickups(self, t: float) -> None:
        coming = np.flatnonzero(
            (self.taxi_state == int(TaxiState.TO_PICKUP)) & (self.taxi_slot >= 0)
        )
        if len(coming) == 0:
            return
        segment, junction, left = self._taxi_position(coming)
        ahead = self.routing.time_from_segment_end(
            torch.as_tensor(segment),
            torch.as_tensor(self.taxi_target[coming]),
            robotaxi=True,
        ).numpy()
        at_pickup = junction == self.taxi_target[coming]
        eta = left + np.where(at_pickup, 0.0, ahead)
        late = coming[eta > self.config.patience_s]
        if len(late) == 0:
            return
        trips = self.taxi_trip[late]
        self.ledger.set("cancelled", trips, 1)
        self._start_cars(trips, t)
        self.taxi_trip[late] = -1
        self.taxi_state[late] = int(TaxiState.TO_DEPOT)
        self.taxi_target[late] = self._depot_junction[
            self._nearest_depot_of_junction[junction[eta > self.config.patience_s]]
        ]

    def _start_cars(self, trips: np.ndarray, t: float) -> None:
        if len(trips) == 0:
            return
        origin = torch.as_tensor(self.ledger.column("origin_junction")[trips])
        dest = torch.as_tensor(self.ledger.column("destination_junction")[trips])
        segment = self.routing.first_segment(
            origin,
            dest,
            torch.zeros(len(trips), dtype=torch.bool),
            self.sim.segment_travel_estimate_s,
        )
        slots = self._add(segment, int(VehicleKind.CAR))
        self._slot_trip[slots.numpy()] = trips
        self.ledger.set("mode", trips, int(TripMode.CAR))
        self.ledger.set("car_start_s", trips, t)

    def _add(self, segments: Tensor, kind: int) -> Tensor:
        slots = self.sim.add_vehicles(
            segments, torch.full((len(segments),), kind, dtype=torch.int64)
        )
        if len(self.sim.vehicle_state) > len(self._slot_taxi):
            grow = len(self.sim.vehicle_state) - len(self._slot_taxi)
            self._slot_taxi = np.concatenate(
                [self._slot_taxi, np.full(grow, -1, dtype=np.int64)]
            )
            self._slot_trip = np.concatenate(
                [self._slot_trip, np.full(grow, -1, dtype=np.int64)]
            )
        return slots

    # ------------------------------------------------------------------ policy

    def decide(self, simulator: QueueSimulator, vehicles: Tensor) -> Tensor:
        """Next movement for every vehicle at a junction (TurnPolicy)."""
        t = simulator.time_s
        v = vehicles.numpy()
        segment = simulator.vehicle_segment[vehicles]
        junction = self.net.segment_to[segment].numpy()
        moves = np.full(len(v), EXIT, dtype=np.int64)
        target = np.full(len(v), -1, dtype=np.int64)

        # Private cars: leave at the destination, otherwise keep going.
        car = self._slot_trip[v] >= 0
        car_trip = self._slot_trip[v[car]]
        car_dest = self.ledger.column("destination_junction")[car_trip]
        arrived = junction[car] == car_dest
        self.ledger.set("arrival_s", car_trip[arrived], t)
        self._slot_trip[v[car][arrived]] = -1
        target[np.flatnonzero(car)[~arrived]] = car_dest[~arrived]

        # Robotaxis: pickups, drop-offs, depot returns.
        taxi_rows = np.flatnonzero(self._slot_taxi[v] >= 0)
        taxi = self._slot_taxi[v[taxi_rows]]
        at = junction[taxi_rows]
        pickup = (self.taxi_state[taxi] == int(TaxiState.TO_PICKUP)) & (
            at == self.taxi_target[taxi]
        )
        self._board(taxi[pickup], t)
        drop = (self.taxi_state[taxi] == int(TaxiState.CARRYING)) & (
            at == self.taxi_target[taxi]
        )
        dropped = taxi[drop]
        self.ledger.set("arrival_s", self.taxi_trip[dropped], t)
        self._after_dropoff(dropped, at[drop], t)
        home = (self.taxi_state[taxi] == int(TaxiState.TO_DEPOT)) & (
            at == self.taxi_target[taxi]
        )
        for k in taxi[home]:
            depot = int(self._nearest_depot_of_junction[self.taxi_target[k]])
            self._idle[depot].append(int(k))
            self.taxi_depot[k] = depot
        self.taxi_state[taxi[home]] = int(TaxiState.DEPOT)
        self._slot_taxi[v[taxi_rows[home]]] = -1
        self.taxi_slot[taxi[home]] = -1
        keep = ~home
        target[taxi_rows[keep]] = self.taxi_target[taxi[keep]]

        going = np.flatnonzero(target >= 0)
        if len(going):
            robotaxi = torch.as_tensor(self._slot_taxi[v[going]] >= 0)
            chosen = self.routing.next_movement(
                segment[going],
                torch.as_tensor(target[going]),
                robotaxi,
                simulator.segment_travel_estimate_s,
            ).numpy()
            moves[going] = chosen
            taxi_of = self._slot_taxi[v[going]]
            carrying = np.zeros(len(going), dtype=bool)
            has_taxi = taxi_of >= 0
            carrying[has_taxi] = self.taxi_state[taxi_of[has_taxi]] == int(
                TaxiState.CARRYING
            )
            into_tunnel = self._is_tunnel_segment[
                self.net.movement_to[torch.as_tensor(chosen)].numpy()
            ]
            rides = carrying & into_tunnel
            if rides.any():
                self.ledger.set(
                    "used_tunnel", self.taxi_trip[self._slot_taxi[v[going[rides]]]], 1
                )
        return torch.as_tensor(moves)


def depot_split(
    demand: DemandModel, depot_xy: np.ndarray, fleet: int, samples: int, seed: int
) -> np.ndarray:
    """Robotaxis per depot, proportional to early-morning demand nearest each.

    Samples origins from the first period's origin mixture (off-land points
    dropped), assigns each to its nearest depot, and rounds the fleet by
    largest remainder (research/learning-methods/scripted-routing-and-trips.md).
    """
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(seed)
    weights = demand.origin_weights[0]
    component = rng.choice(len(weights), size=samples, p=weights / weights.sum())
    z = rng.standard_normal((samples, 2))
    chol = np.linalg.cholesky(demand.origin_covariances[0])
    points = demand.origin_means[0][component] + np.einsum(
        "nij,nj->ni", chol[component], z
    )
    cell = np.floor((points - demand.raster_origin_m) / demand.raster_cell_m).astype(
        np.int64
    )
    rows, cols = demand.raster_grid.shape
    ok = (
        (cell[:, 1] >= 0)
        & (cell[:, 1] < rows)
        & (cell[:, 0] >= 0)
        & (cell[:, 0] < cols)
    )
    ok[ok] = demand.raster_grid[cell[ok, 1], cell[ok, 0]] >= 0
    _, nearest = cKDTree(depot_xy).query(points[ok])
    share = (
        np.bincount(np.asarray(nearest, dtype=np.int64), minlength=len(depot_xy))
        / ok.sum()
    )
    exact = share * fleet
    counts = np.floor(exact).astype(np.int64)
    order = np.argsort(-(exact - counts), kind="stable")
    counts[order[: fleet - counts.sum()]] += 1
    return counts
