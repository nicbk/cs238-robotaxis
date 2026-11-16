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
refresh snapshots the estimates; each destination's row is computed from
that snapshot, so the answers are the same as computing every row at the
refresh, whenever and wherever a row is computed.

With worker processes (route_workers.py), the tables and each refresh's
graph sit in shared memory. At a refresh the workers start computing, ahead
of need, the rows of every vehicle on the road (the caller lists them); the
main process keeps simulating and waits only for a row it needs that is not
ready. Rows needed but not prefetched go to the workers ahead of queued
prefetches, or are computed in the main process when only one or two are
missing.
"""

from __future__ import annotations

# scipy ships no type stubs; only these checks are relaxed, in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
# pyright: reportAttributeAccessIssue=false
import contextlib
import multiprocessing
import time
from collections import deque
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures import wait as wait_for
from multiprocessing.shared_memory import SharedMemory
from typing import Any

import numpy as np
import torch
from jaxtyping import Bool, Float, Int
from torch import Tensor

from cs238_robotaxis.policies.route_workers import (
    RowTask,
    SharedArray,
    SharedGraph,
    compute_rows,
    distance_rows,
)
from cs238_robotaxis.simulation.network_tensors import NetworkTensors

NAMES = ("car", "robotaxi")
CHUNK = 32  # rows per worker task
IN_MAIN_MAX = 2  # missing rows computed in the main process instead of a worker
IN_FLIGHT_PER_WORKER = 2  # prefetch tasks queued per worker at a time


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
        # Wall clock the main process spends computing rows or waiting for
        # them (with workers, rows computed ahead in parallel are not counted).
        self.compute_wall_s = 0.0
        self._pool: ProcessPoolExecutor | None = None
        n = net.num_junctions
        self._ready = {name: np.zeros(n, dtype=bool) for name in NAMES}
        # Shared memory (workers > 1): tables, current graphs, pending tasks.
        self._blocks: list[SharedMemory] = []
        self._table_specs: dict[str, SharedArray] = {}
        self._graph_specs: dict[str, SharedGraph] = {}
        self._graph_blocks: list[SharedMemory] = []
        # Worker tasks in flight (future -> table, destinations), the task
        # computing each destination's row, and destinations queued to prefetch.
        self._tasks: dict[Future[int], tuple[str, np.ndarray]] = {}
        self._in_flight_rows: dict[str, dict[int, Future[int]]] = {
            name: {} for name in NAMES
        }
        self._queue: dict[str, deque[int]] = {name: deque() for name in NAMES}

        legal = net.movement_legal
        car_moves = (
            legal & ~robotaxi_only[net.movement_to] & ~robotaxi_only[net.movement_from]
        )
        self._movement_mask = {"car": car_moves, "robotaxi": legal}
        # Without robotaxi-only segments (no tunnels: setups H, S0, L0) the
        # robotaxi graph is the car graph, so its table is the car table: one
        # table is computed and both names read it.
        same = bool(torch.equal(car_moves, legal)) and bool(self._car_segments.all())
        self._names: tuple[str, ...] = ("car",) if same else NAMES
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

    def refresh(
        self,
        estimate_s: Float[Tensor, " S"],
        time_s: float,
        prefetch: dict[str, np.ndarray] | None = None,
    ) -> None:
        """Snapshot the travel-time estimates; rows are recomputed from it.

        Args:
            estimate_s: (S,) float64 travel time per segment, seconds.
            time_s: simulation time of the refresh.
            prefetch: per table ("car", "robotaxi"), destination junctions
                certain to be needed this period (those of vehicles on the
                road). With workers, they start computing at once, in the
                background, while the main process simulates.
        """
        began = time.time()
        self._finish_pending()  # no task may still write rows of the old snapshot
        if self.car_table.shape[0] == 0:
            self._allocate_tables()
        self._graphs = {
            name: self._reversed_turn_graph(estimate_s, name) for name in self._names
        }
        for ready in self._ready.values():
            ready[:] = False
        if self.workers > 1:
            self._share_graphs()
            for name in self._names:
                self._queue[name] = deque()
            for key, wanted in (prefetch or {}).items():
                self._queue[self._table_name(key == "robotaxi")].extend(
                    np.unique(wanted).tolist()
                )
            self._pump()
        self.refreshed_at_s = time_s
        self.compute_wall_s += time.time() - began

    def prefetch(self, destinations: np.ndarray, robotaxi: bool) -> None:
        """Queue rows to compute in the background, if there are workers.

        A hint only: rows are still computed on demand by `ensure`, and the
        values are the same either way.
        """
        if self.workers <= 1:
            return
        name = self._table_name(robotaxi)
        self._queue[name].extend(np.unique(destinations).tolist())
        self._pump()

    def ensure(self, destinations: np.ndarray, robotaxi: bool) -> None:
        """Make sure the rows of these destinations are computed this period."""
        name = self._table_name(robotaxi)
        if self.workers > 1:
            self._pump()
        unique = np.unique(destinations)
        missing = unique[~self._ready[name][unique]]
        if len(missing) == 0:
            return
        began = time.time()
        in_flight = self._in_flight_rows[name]
        needed = {in_flight[d] for d in missing.tolist() if d in in_flight}
        new = np.array(
            [d for d in missing.tolist() if d not in in_flight], dtype=np.int64
        )
        if self.workers <= 1 or len(new) <= IN_MAIN_MAX:
            if len(new):
                table = self.car_table if name == "car" else self.robotaxi_table
                table[new] = distance_rows(
                    self._graphs[name], new, self.net.num_segments
                )
                self._ready[name][new] = True
                self.rows_computed += len(new)
        else:
            # Needed now: straight to the workers, ahead of queued prefetches.
            needed |= set(self._submit(name, new))
        if needed:
            wait_for(needed)
            self._pump()
        self.compute_wall_s += time.time() - began

    # ----------------------------------------------------- shared memory (workers)

    def _allocate_tables(self) -> None:
        shape = (self.net.num_junctions, self.net.num_segments)
        full = np.full(shape, np.inf, dtype=np.float32)
        if self.workers <= 1:
            self.car_table = full
            self.robotaxi_table = full.copy() if len(self._names) == 2 else full
            return
        for name in self._names:
            spec, block, view = SharedArray.create(full)
            self._blocks.append(block)
            self._table_specs[name] = spec
            if name == "car":
                self.car_table = view
            else:
                self.robotaxi_table = view
        if len(self._names) == 1:
            self.robotaxi_table = self.car_table

    def _share_graphs(self) -> None:
        old = self._graph_blocks
        self._graph_blocks = []
        for name, graph in self._graphs.items():
            parts = []
            for array in (graph.indptr, graph.indices, graph.data):
                spec, block, _ = SharedArray.create(np.ascontiguousarray(array))
                self._graph_blocks.append(block)
                parts.append(spec)
            self._graph_specs[name] = SharedGraph(*parts, size=graph.shape[0])
        for block in old:  # every task on them has finished (_finish_pending)
            block.close()
            block.unlink()

    def _submit(self, name: str, destinations: np.ndarray) -> list[Future[int]]:
        """Send rows to the workers in chunks; return the tasks."""
        pool = self._worker_pool()
        futures: list[Future[int]] = []
        for start in range(0, len(destinations), CHUNK):
            chunk = destinations[start : start + CHUNK]
            task = RowTask(
                self._graph_specs[name],
                self._table_specs[name],
                chunk,
                self.net.num_segments,
            )
            future = pool.submit(compute_rows, task)
            self._tasks[future] = (name, chunk)
            for d in chunk.tolist():
                self._in_flight_rows[name][d] = future
            self.rows_computed += len(chunk)
            futures.append(future)
        return futures

    def _pump(self) -> None:
        """Record finished tasks; keep the workers busy with queued prefetches.

        At most `IN_FLIGHT_PER_WORKER` tasks per worker are in flight, so a row
        needed now never waits behind a long prefetch backlog.
        """
        for future in [f for f in self._tasks if f.done()]:
            name, chunk = self._tasks.pop(future)
            future.result()  # re-raise a worker's error here
            self._ready[name][chunk] = True
            rows = self._in_flight_rows[name]
            for d in chunk.tolist():
                if rows.get(d) is future:
                    del rows[d]
        limit = self.workers * IN_FLIGHT_PER_WORKER
        while len(self._tasks) < limit and any(self._queue.values()):
            for name in self._names:
                queue, chunk = self._queue[name], dict[int, None]()
                while queue and len(chunk) < CHUNK:
                    d = queue.popleft()  # queued more than once: taken once
                    if not self._ready[name][d] and d not in self._in_flight_rows[name]:
                        chunk[d] = None
                if chunk:
                    self._submit(name, np.array(list(chunk), dtype=np.int64))

    def _finish_pending(self) -> None:
        """Drop queued prefetches; cancel tasks not started; wait for the rest."""
        for queue in self._queue.values():
            queue.clear()
        futures = set(self._tasks)
        for future in futures:
            future.cancel()
        wait_for(futures)
        for future in futures:
            if not future.cancelled():
                future.result()
        self._tasks.clear()
        for rows in self._in_flight_rows.values():
            rows.clear()

    def _table_name(self, robotaxi: bool) -> str:
        """The table a vehicle reads: "car" for robotaxis too without tunnels."""
        return "robotaxi" if robotaxi and len(self._names) == 2 else "car"

    def _worker_pool(self) -> ProcessPoolExecutor:
        """One pool for the whole run, started with "spawn".

        "fork" would copy this process, whose PyTorch threads can deadlock a
        forked child; "spawn" starts clean workers. They keep only open
        shared-memory blocks between calls (route_workers.py). Spawned workers
        import the main module, so a script that runs a day must keep its code
        under `if __name__ == "__main__":`, or each
        worker re-runs the script (Python's multiprocessing rule).
        """
        if self._pool is None:
            context = multiprocessing.get_context("spawn")
            self._pool = ProcessPoolExecutor(self.workers, mp_context=context)
        return self._pool

    def close(self) -> None:
        """Stop the worker processes and free the shared memory."""
        if self._pool is not None:
            self._finish_pending()
            self._pool.shutdown()
            self._pool = None
        self.car_table = np.zeros((0, 0), dtype=np.float32)
        self.robotaxi_table = np.zeros((0, 0), dtype=np.float32)
        for block in self._blocks + self._graph_blocks:
            # A table view still referenced elsewhere keeps the block mapped.
            with contextlib.suppress(BufferError):
                block.close()
            block.unlink()
        self._blocks, self._graph_blocks = [], []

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
