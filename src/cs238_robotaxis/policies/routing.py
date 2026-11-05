"""Fastest-route tables, refreshed on current travel times.

Decided (research/learning-methods/scripted-routing-and-trips.md, decisions
1-3): every refresh, the travel time to every destination junction is
computed on the current segment travel-time estimates; a vehicle at the end
of a segment takes the legal movement minimizing (time on the next segment +
time from that segment's end to the destination). Two tables: private cars
(surface only) and robotaxis (tunnels and ramps too).

Routes are searched on the graph of legal turns, not of junctions: one node
per segment, one edge per legal movement, so a route never needs a forbidden
U-turn. (A junction graph ignores turn rules, and a vehicle following it can
circle forever trying to make a turn it may not take.) Each destination
junction is a sink node reached at zero cost from every segment ending there.

Tables are float32 arrays indexed [destination junction, segment]: the time
(s) from the end of the segment to the destination, +inf if unreachable. A
refresh snapshots the estimates; each destination's row is computed the
first time it is needed in that period, always from the snapshot, so the
answers are the same as computing every row at the refresh. Large batches are
split across worker processes by destination; each gets the graph and its
destinations and returns distances, so no state is shared.
"""

from __future__ import annotations

# scipy ships no type stubs; only these checks are relaxed, in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
# pyright: reportAttributeAccessIssue=false
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np
import torch
from jaxtyping import Bool, Float, Int
from torch import Tensor

from cs238_robotaxis.simulation.network_tensors import NetworkTensors


def _distances_to(args: tuple[Any, np.ndarray, int]) -> np.ndarray:
    """Worker: time from each segment's end to each destination in a chunk."""
    from scipy.sparse.csgraph import dijkstra

    reversed_graph, destinations, num_segments = args
    sinks = num_segments + destinations
    return dijkstra(reversed_graph, directed=True, indices=sinks)[
        :, :num_segments
    ].astype(np.float32)


class RoutingTables:
    """Holds both tables and answers routing questions in batches."""

    def __init__(self, net: NetworkTensors, workers: int = 4) -> None:
        """Precompute candidate movements and outgoing segments."""
        self.net = net
        self.workers = workers
        robotaxi_only = net.segment_robotaxi_only
        self._car_segments = ~robotaxi_only
        self.car_table = np.zeros((0, 0), dtype=np.float32)
        self.robotaxi_table = np.zeros((0, 0), dtype=np.float32)
        self.refreshed_at_s = -np.inf
        self.rows_computed = 0
        self.compute_wall_s = 0.0  # wall clock spent computing rows
        self._pool: ProcessPoolExecutor | None = None

        legal = net.movement_legal
        car_moves = (
            legal & ~robotaxi_only[net.movement_to] & ~robotaxi_only[net.movement_from]
        )
        self._movement_mask = {"car": car_moves, "robotaxi": legal}
        self._moves_car = _padded_by_key(
            net.movement_from[car_moves],
            torch.nonzero(car_moves).flatten(),
            net.num_segments,
        )
        self._moves_taxi = _padded_by_key(
            net.movement_from[legal], torch.nonzero(legal).flatten(), net.num_segments
        )
        segments = torch.arange(net.num_segments)
        car = self._car_segments
        self._out_car = _padded_by_key(
            net.segment_from[car], segments[car], net.num_junctions
        )
        self._out_taxi = _padded_by_key(net.segment_from, segments, net.num_junctions)

    # ----------------------------------------------------------------- refresh

    def refresh(self, estimate_s: Float[Tensor, " S"], time_s: float) -> None:
        """Snapshot the travel-time estimates; rows are recomputed on demand."""
        shape = (self.net.num_junctions, self.net.num_segments)
        if self.car_table.shape != shape:
            self.car_table = np.full(shape, np.inf, dtype=np.float32)
            self.robotaxi_table = np.full(shape, np.inf, dtype=np.float32)
        self._graphs = {
            name: self._reversed_turn_graph(estimate_s, name)
            for name in ("car", "robotaxi")
        }
        n = self.net.num_junctions
        self._ready = {
            "car": np.zeros(n, dtype=bool),
            "robotaxi": np.zeros(n, dtype=bool),
        }
        self.refreshed_at_s = time_s

    def ensure(self, destinations: np.ndarray, robotaxi: bool) -> None:
        """Compute the rows of these destinations if not yet done this period."""
        name = "robotaxi" if robotaxi else "car"
        unique = np.unique(destinations)
        missing = unique[~self._ready[name][unique]]
        if len(missing) == 0:
            return
        began = time.time()
        graph = self._graphs[name]
        segments = self.net.num_segments
        if self.workers <= 1 or len(missing) < 128:
            rows = _distances_to((graph, missing, segments))
        else:
            chunks = np.array_split(missing, self.workers * 2)
            parts = self._worker_pool().map(
                _distances_to, [(graph, c, segments) for c in chunks]
            )
            rows = np.concatenate(list(parts))
        table = self.robotaxi_table if robotaxi else self.car_table
        table[missing] = rows
        self._ready[name][missing] = True
        self.rows_computed += len(missing)
        self.compute_wall_s += time.time() - began

    def _worker_pool(self) -> ProcessPoolExecutor:
        """One pool for the whole run, started with "spawn".

        "fork" would copy this process, whose PyTorch threads can deadlock a
        forked child; "spawn" starts clean workers. They hold no state between
        calls. Spawned workers import the main module, so a script that runs
        a day must keep its code under `if __name__ == "__main__":`, or each
        worker re-runs the script (Python's multiprocessing rule).
        """
        if self._pool is None:
            context = multiprocessing.get_context("spawn")
            self._pool = ProcessPoolExecutor(self.workers, mp_context=context)
        return self._pool

    def close(self) -> None:
        """Stop the worker processes, if any were started."""
        if self._pool is not None:
            self._pool.shutdown()
            self._pool = None

    def _reversed_turn_graph(self, estimate_s: Tensor, name: str) -> Any:
        """Turn graph with edges reversed, plus one sink node per junction.

        Nodes 0..S-1 are segments, S..S+J-1 junction sinks. A legal movement
        s -> t becomes edge t -> s weighing t's travel time; each segment s
        gets edge sink(to(s)) -> s weighing 0. Dijkstra from a sink then
        gives, per segment, the time from its end to that junction.
        """
        from scipy.sparse import csr_matrix

        net = self.net
        moves = self._movement_mask[name]
        frm = net.movement_from[moves].numpy()
        to = net.movement_to[moves].numpy()
        weight = estimate_s[net.movement_to[moves]].numpy()
        keep = (
            self._car_segments if name == "car" else torch.ones_like(self._car_segments)
        ).numpy()
        seg = np.flatnonzero(keep)
        sink = net.num_segments + net.segment_to.numpy()[seg]
        rows = np.concatenate([to, sink])
        cols = np.concatenate([frm, seg])
        # Zero-weight edges vanish in a sparse matrix, so give sinks a tiny weight.
        data = np.concatenate([weight, np.full(len(seg), 1e-9)])
        size = net.num_segments + net.num_junctions
        return csr_matrix((data, (rows, cols)), shape=(size, size))

    # ---------------------------------------------------------------- queries

    def time_from_segment_end(
        self, segment: Int[Tensor, " n"], destination: Int[Tensor, " n"], robotaxi: bool
    ) -> Float[Tensor, " n"]:
        """Table time (s) from the end of each segment to its destination junction."""
        self.ensure(destination.numpy(), robotaxi)
        table = self.robotaxi_table if robotaxi else self.car_table
        return torch.as_tensor(
            table[destination.numpy(), segment.numpy()], dtype=torch.float64
        )

    def time_from_junction(
        self,
        junction: Int[Tensor, " n"],
        destination: Int[Tensor, " n"],
        robotaxi: bool,
        estimate_s: Float[Tensor, " S"],
    ) -> Float[Tensor, " n"]:
        """Fastest time (s) from entering the road at a junction to a destination."""
        flag = torch.full((len(junction),), robotaxi, dtype=torch.bool)
        first = self.first_segment(junction, destination, flag, estimate_s)
        after = self.time_from_segment_end(first, destination, robotaxi)
        time = estimate_s[first] + after
        return torch.where(junction == destination, torch.zeros_like(time), time)

    def next_movement(
        self,
        segment: Int[Tensor, " n"],
        destination: Int[Tensor, " n"],
        robotaxi: Bool[Tensor, " n"],
        estimate_s: Float[Tensor, " S"],
    ) -> Int[Tensor, " n"]:
        """Best legal movement at the end of `segment` towards `destination`."""
        width = max(self._moves_taxi.shape[1], self._moves_car.shape[1])
        candidates = torch.where(
            robotaxi[:, None],
            _take(self._moves_taxi, segment, width),
            _take(self._moves_car, segment, width),
        )
        return self._best(
            candidates, self.net.movement_to, destination, robotaxi, estimate_s
        )

    def first_segment(
        self,
        junction: Int[Tensor, " n"],
        destination: Int[Tensor, " n"],
        robotaxi: Bool[Tensor, " n"],
        estimate_s: Float[Tensor, " S"],
    ) -> Int[Tensor, " n"]:
        """Best segment to enter the road on, from `junction` to `destination`."""
        width = max(self._out_taxi.shape[1], self._out_car.shape[1])
        candidates = torch.where(
            robotaxi[:, None],
            _take(self._out_taxi, junction, width),
            _take(self._out_car, junction, width),
        )
        return self._best(
            candidates,
            torch.arange(self.net.num_segments),
            destination,
            robotaxi,
            estimate_s,
        )

    def _best(
        self,
        candidates: Tensor,
        to_segment_of: Tensor,
        destination: Tensor,
        robotaxi: Tensor,
        estimate_s: Tensor,
    ) -> Tensor:
        dest = destination.numpy()
        taxi_mask = robotaxi.numpy()
        self.ensure(dest[taxi_mask], robotaxi=True)
        self.ensure(dest[~taxi_mask], robotaxi=False)
        valid = candidates >= 0
        safe = candidates.clamp(min=0)
        next_segment = to_segment_of[safe]
        rows = destination[:, None].numpy()
        columns = next_segment.numpy()
        car = torch.as_tensor(self.car_table[rows, columns], dtype=torch.float64)
        taxi = torch.as_tensor(self.robotaxi_table[rows, columns], dtype=torch.float64)
        remaining = torch.where(robotaxi[:, None], taxi, car)
        cost = torch.where(
            valid,
            estimate_s[next_segment] + remaining,
            torch.full_like(remaining, float("inf")),
        )
        choice = torch.argmin(cost, dim=1)
        chosen = candidates[torch.arange(len(candidates)), choice]
        if bool((chosen < 0).any()):
            # A vehicle with no legal way on is a network or routing defect;
            # never let it fall through to "leave the road" silently.
            raise RuntimeError(
                f"{int((chosen < 0).sum())} vehicles have no legal movement"
            )
        return chosen


def _padded_by_key(key: Tensor, values: Tensor, size: int) -> Tensor:
    """Values grouped by key into a (size, width) table padded with -1."""
    order = torch.argsort(key, stable=True)
    key, values = key[order], values[order]
    counts = torch.bincount(key, minlength=size)
    width = int(counts.max()) if len(counts) else 1
    table = torch.full((size, max(width, 1)), -1, dtype=torch.int64)
    start = torch.cumsum(counts, 0) - counts
    column = torch.arange(len(key)) - start[key]
    table[key, column] = values
    return table


def _take(table: Tensor, rows: Tensor, width: int) -> Tensor:
    """Rows of a padded table, widened with -1 to `width` columns."""
    out = table[rows]
    if out.shape[1] < width:
        pad = torch.full((len(rows), width - out.shape[1]), -1, dtype=torch.int64)
        out = torch.cat([out, pad], dim=1)
    return out
