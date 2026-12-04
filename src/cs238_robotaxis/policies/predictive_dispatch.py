"""Experiment A: predictive dispatch with a learned belief over travel times.

Decided by the author on 2026-11-16; the design and its open values are in
research/learning-methods/dispatch-experiment-a.md. Only the dispatcher
changes: the human rule, routing, demand and network are the scripted ones.

Two parts:

1. `TravelTimeBelief`: Bayesian linear regression with a conjugate
   Normal-inverse-gamma prior, learning how the simulator's own travel-time
   estimates (route tables refreshed every 5 minutes) relate to the times
   vehicles really take:

       log tau = beta^T x + eps,   eps ~ N(0, sigma^2)

   with x = [1, log(estimate_s), staleness] (`features`). Fitted on robotaxi
   pickup legs of a training window; the predictive distribution of log tau
   is a Student-t.

2. `PredictiveDay`: a scripted day whose dispatcher also offers a request to
   robotaxis about to drop off a passenger (the request is queued on them),
   and compares candidates by predicted pickup time. One decision per
   request, in request order (a myopic maximum-expected-utility rule):

   - candidates: the `NEAREST` nearest free robotaxis, the `NEAREST`
     nearest busy robotaxis (by drop-off point) with no passenger queued
     and an estimated `BUSY_HORIZON_S` or less to finish, and the nearest
     depot with an idle robotaxi;
   - pickup time of a candidate: one leg (free, depot) or two (busy: rest of
     the ride, then drive to the passenger), each sampled from the belief;
   - choice by policy: "plugin" (raw estimates, no belief), "mean"
     (expected pickup time), "risk" (80th percentile), or "routed" (raw
     estimates, free robotaxis and depots only: separates choosing by route
     time from chaining), or "aligned" ("mean", and a robotaxi is offered
     only if the passenger's expected door-to-door time by robotaxi beats
     their expected drive plus a parking-and-walk time: the evaluation's own
     objective; author, 2026-11-16, "why not fix that").

   The quote shown to the human is always the raw estimate of the chosen
   candidate, as in the scripted runs, so the human sees the same kind of
   number in every policy and only the choice of robotaxi differs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import torch

from cs238_robotaxis.policies.scripted_day import ScriptedDay, TaxiState
from cs238_robotaxis.policies.trips import TripMode

NEAREST = 8  # candidates of each kind, nearest by straight-line distance
BUSY_HORIZON_S = 300.0  # busy robotaxis this close to finishing are candidates
SAMPLES = 64  # Monte Carlo samples of each candidate's pickup time
RISK_QUANTILE = 0.8
MIN_ESTIMATE_S = 10.0  # log of estimates below this is clamped
POLICIES = ("plugin", "mean", "risk", "routed", "aligned")


@dataclass(frozen=True)
class TravelTimeBelief:
    """Posterior of a Bayesian linear regression of log actual time.

    Attributes:
        mean: (F,) posterior mean of beta.
        precision: (F, F) posterior precision of beta (before sigma^2).
        shape, scale: inverse-gamma posterior of sigma^2.
        samples: number of training legs.
    """

    mean: np.ndarray
    precision: np.ndarray
    shape: float
    scale: float
    samples: int

    @staticmethod
    def features(estimate_s: np.ndarray, staleness: np.ndarray | float) -> np.ndarray:
        """Inputs x for estimates (s) made `staleness` (0-1) into a refresh: (N, 3)."""
        estimate = np.maximum(np.asarray(estimate_s, dtype=np.float64), MIN_ESTIMATE_S)
        stale = np.broadcast_to(np.asarray(staleness, dtype=np.float64), estimate.shape)
        return np.stack([np.ones_like(estimate), np.log(estimate), stale], axis=1)

    @classmethod
    def fit(cls, x: np.ndarray, log_actual: np.ndarray) -> TravelTimeBelief:
        """Conjugate update from a weak prior centred on 'the estimate is right'.

        Args:
            x: (N, F) features.
            log_actual: (N,) log seconds actually taken.
        """
        prior_mean = np.array([0.0, 1.0, 0.0])
        prior_precision = 0.01 * np.eye(3)
        prior_shape, prior_scale = 1.0, 1.0
        precision = prior_precision + x.T @ x
        mean = np.linalg.solve(
            precision, prior_precision @ prior_mean + x.T @ log_actual
        )
        shape = prior_shape + len(log_actual) / 2
        scale = prior_scale + 0.5 * (
            log_actual @ log_actual
            + prior_mean @ prior_precision @ prior_mean
            - mean @ precision @ mean
        )
        return cls(mean, precision, float(shape), float(scale), len(log_actual))

    @classmethod
    def fit_from_trips(
        cls, trips: pd.DataFrame, start_s: float, end_s: float, refresh_s: float = 300.0
    ) -> TravelTimeBelief:
        """Fit on the robotaxi pickup legs of trips requested in [start_s, end_s).

        Each leg pairs the ETA quoted at assignment (the raw estimate) with
        the time the pickup really took. Legs cancelled before pickup have no
        actual time and are left out (a small bias towards faster legs,
        recorded in the design document). Staleness is the time since the
        last route refresh, which happen every `refresh_s` from 3:00 a.m.
        """
        legs = trips[
            (trips["request_s"] >= start_s)
            & (trips["request_s"] < end_s)
            & (trips["mode"] == int(TripMode.ROBOTAXI))
            & (trips["pickup_s"] >= 0)
        ]
        assigned = legs["assigned_s"].to_numpy()
        actual = np.maximum(legs["pickup_s"].to_numpy() - assigned, MIN_ESTIMATE_S)
        x = cls.features(
            legs["quoted_eta_s"].to_numpy(), (assigned % refresh_s) / refresh_s
        )
        return cls.fit(x, np.log(actual))

    @classmethod
    def from_recorded(
        cls, beta: tuple[float, ...], sigma: float, legs: int
    ) -> TravelTimeBelief:
        """A belief rebuilt from a recorded fit's coefficients, noise and size.

        Used on 2026-12-04, when the fitted trip files had been lost: with
        about 20,000 legs the posterior's parameter spread is negligible, so
        the precision is set to legs x identity and the noise to the recorded
        sigma. The predictive spread is then the recorded noise.
        """
        shape = 1.0 + legs / 2.0
        return cls(
            np.asarray(beta, dtype=np.float64),
            legs * np.eye(len(beta)),
            shape,
            sigma**2 * (shape - 1.0),
            legs,
        )

    def sample(self, x: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
        """Predictive samples of the actual time (s): (N, n)."""
        centre = x @ self.mean
        spread = np.einsum("ni,ij,nj->n", x, np.linalg.inv(self.precision), x)
        scale = np.sqrt(self.scale / self.shape * (1.0 + spread))
        draws = rng.standard_t(2 * self.shape, size=(len(x), n))
        return np.exp(centre[:, None] + scale[:, None] * draws)

    def expected(self, x: np.ndarray) -> np.ndarray:
        """Expected actual time (s), log-normal approximation: (N,).

        exp(mean + variance / 2), with the predictive variance. Deterministic,
        so two estimates compared with each other carry no sampling noise.
        """
        centre = x @ self.mean
        spread = np.einsum("ni,ij,nj->n", x, np.linalg.inv(self.precision), x)
        variance = self.scale / (self.shape - 1) * (1.0 + spread)
        return np.exp(centre + variance / 2)

    def describe(self) -> dict[str, Any]:
        """The fitted values, for the run record."""
        return {
            "beta": [round(float(v), 4) for v in self.mean],
            "sigma": round(float(np.sqrt(self.scale / (self.shape - 1))), 4),
            "legs": self.samples,
            "features": ["1", "log(estimate_s)", "staleness"],
        }


class PredictiveDay(ScriptedDay):
    """A scripted day whose dispatcher queues requests on busy robotaxis too."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """As `ScriptedDay`, plus the dispatcher's own state."""
        super().__init__(*args, **kwargs)
        self.resumed()

    def resumed(self) -> None:
        """Set up the dispatcher's own state (a snapshot holds the scripted day's)."""
        # The passenger queued on each robotaxi, to pick up after its drop-off.
        self.taxi_next_trip = np.full(len(self.taxi_state), -1, dtype=np.int64)
        self.policy = "plugin"
        self.belief: TravelTimeBelief | None = None
        self._rng = np.random.default_rng(0)
        self.counts = {
            "free": 0,
            "depot": 0,
            "busy": 0,
            "denied": 0,
            "queued_cancelled": 0,
            "declined": 0,
        }
        self.parking_s = 0.0

    def configure(
        self,
        policy: str,
        belief: TravelTimeBelief | None,
        seed: int,
        parking_s: float = 0.0,
    ) -> None:
        """Choose the policy; "mean", "risk" and "aligned" need a belief.

        `parking_s` is the parking-and-walk time a car trip carries, used by
        "aligned" to decide whether a robotaxi is worth offering.
        """
        if policy not in POLICIES:
            raise ValueError(f"policy {policy!r} not in {POLICIES}")
        if policy in ("mean", "risk", "aligned") and belief is None:
            raise ValueError(f"policy {policy!r} needs a belief")
        self.policy, self.belief, self.parking_s = policy, belief, parking_s
        # Its own generator, so sampling never shifts any other random stream.
        self._rng = np.random.default_rng([seed, 238])

    def dispatch_counts(self) -> dict[str, int]:
        """How requests were dispatched (for the summary)."""
        return dict(self.counts)

    # -------------------------------------------------------------- dispatch

    def _remaining(self, taxis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Estimated time (s) for robotaxis to reach their targets, and segments."""
        segment, junction, left = self._taxi_position(taxis)
        target = self.taxi_target[taxis]
        ahead = self.routing.time_from_segment_end(
            torch.as_tensor(segment), torch.as_tensor(target), robotaxi=True
        ).numpy()
        return left + np.where(junction == target, 0.0, ahead), segment

    def _score(self, legs: list[np.ndarray], staleness: float) -> np.ndarray:
        """Score of each candidate (lower is better) from its legs' estimates (s)."""
        raw = np.sum(legs, axis=0)
        if self.policy in ("plugin", "routed"):
            return raw
        assert self.belief is not None
        total = np.zeros((len(raw), SAMPLES))
        for leg in legs:
            used = leg > 0  # a leg of zero (already there) takes no time
            x = TravelTimeBelief.features(leg, staleness)
            total += np.where(
                used[:, None], self.belief.sample(x, SAMPLES, self._rng), 0.0
            )
        if self.policy in ("mean", "aligned"):
            return total.mean(axis=1)
        return np.quantile(total, RISK_QUANTILE, axis=1)

    def _assign(self, t: float) -> None:
        if not self._pending:
            return
        free = np.flatnonzero(
            (self.taxi_state == int(TaxiState.TO_DEPOT)) & (self.taxi_slot >= 0)
        )
        busy = np.zeros(0, dtype=np.int64)
        if self.policy != "routed":
            busy = np.flatnonzero(
                (self.taxi_state == int(TaxiState.CARRYING))
                & (self.taxi_slot >= 0)
                & (self.taxi_next_trip < 0)
            )
        if len(busy):
            remaining, _ = self._remaining(busy)
            soon = remaining <= BUSY_HORIZON_S
            busy, busy_left = busy[soon], remaining[soon]
        else:
            busy_left = np.zeros(0)
        if len(free) == 0 and len(busy) == 0 and not any(self._idle):
            self._drive_now(np.array(self._pending, dtype=np.int64), t)
            return

        if len(free):
            free_segment, free_junction, free_left = self._taxi_position(free)
        else:
            free_segment = free_junction = np.zeros(0, np.int64)
            free_left = np.zeros(0)
        free_xy = self._junction_xy[free_junction]
        busy_drop = self.taxi_target[busy]
        busy_xy = self._junction_xy[busy_drop]
        used_free = np.zeros(len(free), dtype=bool)
        used_busy = np.zeros(len(busy), dtype=bool)
        staleness = (t - self.routing.refreshed_at_s) / self.config.refresh_s
        estimate = self.sim.segment_travel_estimate_s
        origin_col = self.ledger.column("origin_junction")
        dest_col = self.ledger.column("destination_junction")

        decided: set[int] = set()
        for trip in self._pending:
            idle_depots = [d for d, idle in enumerate(self._idle) if idle]
            if used_free.all() and used_busy.all() and not idle_depots:
                break
            origin = int(origin_col[trip])
            here = self._junction_xy[origin]
            kinds: list[str] = []
            index: list[int] = []
            first: list[float] = []
            second: list[float] = []

            open_free = np.flatnonzero(~used_free)
            if len(open_free):
                near = open_free[
                    np.argsort(np.hypot(*(free_xy[open_free] - here).T))[:NEAREST]
                ]
                ahead = self.routing.time_from_segment_end(
                    torch.as_tensor(free_segment[near]),
                    torch.full((len(near),), origin),
                    robotaxi=True,
                ).numpy()
                leg = free_left[near] + np.where(
                    free_junction[near] == origin, 0.0, ahead
                )
                kinds += ["free"] * len(near)
                index += near.tolist()
                first += leg.tolist()
                second += [0.0] * len(near)
            open_busy = np.flatnonzero(~used_busy)
            if len(open_busy):
                near = open_busy[
                    np.argsort(np.hypot(*(busy_xy[open_busy] - here).T))[:NEAREST]
                ]
                leg = self.routing.time_from_junction(
                    torch.as_tensor(busy_drop[near]),
                    torch.full((len(near),), origin),
                    True,
                    estimate,
                ).numpy()
                kinds += ["busy"] * len(near)
                index += near.tolist()
                first += busy_left[near].tolist()
                second += leg.tolist()
            if idle_depots:
                d_xy = self._junction_xy[self._depot_junction[idle_depots]]
                depot = idle_depots[int(np.argmin(np.hypot(*(d_xy - here).T)))]
                start = int(self._depot_junction[depot])
                leg = float(
                    self.routing.time_from_junction(
                        torch.tensor([start]), torch.tensor([origin]), True, estimate
                    )[0]
                )
                kinds.append("depot")
                index.append(depot)
                first.append(leg)
                second.append(0.0)

            legs = [np.array(first), np.array(second)]
            scores = self._score(legs, staleness)
            best = int(np.argmin(scores))
            quote = float(legs[0][best] + legs[1][best])
            decided.add(trip)
            if self.policy == "aligned" and not self._worth_offering(
                float(scores[best]), origin, int(dest_col[trip]), staleness
            ):
                # Not offered: the passenger drives at once, as when no
                # robotaxi is free (no quote, no assignment recorded).
                self._start_cars(np.array([trip]), t)
                self.counts["declined"] += 1
                continue
            self.ledger.set("assigned_s", np.array([trip]), t)
            self.ledger.set("quoted_eta_s", np.array([trip]), quote)
            if quote > self.config.patience_s:
                self.ledger.set("denied", np.array([trip]), 1)
                self._start_cars(np.array([trip]), t)
                self.counts["denied"] += 1
                continue
            kind, k = kinds[best], index[best]
            self.counts[kind] += 1
            dest = int(dest_col[trip])
            if kind == "free":
                used_free[k] = True
                self._commit(int(free[k]), trip, origin, dest, t, from_depot=None)
            elif kind == "depot":
                taxi = self._idle[k].pop()
                start = int(self._depot_junction[k])
                self._commit(taxi, trip, origin, dest, t, from_depot=start)
            else:
                used_busy[k] = True
                taxi = int(busy[k])
                self.taxi_next_trip[taxi] = trip
                self.ledger.set("robotaxi", np.array([trip]), taxi)
        self._drive_now(
            np.array([i for i in self._pending if i not in decided], dtype=np.int64), t
        )

    def _worth_offering(
        self, pickup_s: float, origin: int, dest: int, staleness: float
    ) -> bool:
        """Is E[pickup + ride] < E[drive] + parking, under the belief?

        Args:
            pickup_s: the chosen candidate's expected pickup time (s).
            origin: the trip's origin junction.
            dest: the trip's destination junction.
            staleness: time since the last route refresh / refresh period.

        The belief was fitted on pickup legs; applying it to the ride and the
        drive assumes their estimates err the same way (recorded in
        dispatch-experiment-a.md).
        """
        assert self.belief is not None
        estimate = self.sim.segment_travel_estimate_s
        start, end = torch.tensor([origin]), torch.tensor([dest])
        ride = float(self.routing.time_from_junction(start, end, True, estimate)[0])
        drive = float(self.routing.time_from_junction(start, end, False, estimate)[0])
        x = TravelTimeBelief.features(np.array([ride, drive]), staleness)
        ride_e, drive_e = self.belief.expected(x)
        return pickup_s + float(ride_e) < float(drive_e) + self.parking_s

    def _after_dropoff(self, taxis: np.ndarray, at: np.ndarray, t: float) -> None:
        """Robotaxis with a queued passenger go straight to them; others as scripted."""
        super()._after_dropoff(taxis, at, t)
        origin_col = self.ledger.column("origin_junction")
        for taxi, junction in zip(taxis, at, strict=True):
            trip = int(self.taxi_next_trip[taxi])
            if trip < 0:
                continue
            self.taxi_next_trip[taxi] = -1
            self.taxi_trip[taxi] = trip
            self.taxi_state[taxi] = int(TaxiState.TO_PICKUP)
            self.taxi_target[taxi] = int(origin_col[trip])
            if int(origin_col[trip]) == int(junction):  # waiting right here
                self._board(np.array([taxi]), t)

    def _cancel_slow_pickups(self, t: float) -> None:
        """As scripted; a queued passenger's ETA includes the rest of the ride."""
        super()._cancel_slow_pickups(t)
        queued = np.flatnonzero(self.taxi_next_trip >= 0)
        if len(queued) == 0:
            return
        remaining, _ = self._remaining(queued)
        trips = self.taxi_next_trip[queued]
        leg = self.routing.time_from_junction(
            torch.as_tensor(self.taxi_target[queued]),
            torch.as_tensor(self.ledger.column("origin_junction")[trips]),
            True,
            self.sim.segment_travel_estimate_s,
        ).numpy()
        late = remaining + leg > self.config.patience_s
        if not late.any():
            return
        self.ledger.set("cancelled", trips[late], 1)
        self._start_cars(trips[late], t)
        self.taxi_next_trip[queued[late]] = -1
        self.counts["queued_cancelled"] += int(late.sum())
