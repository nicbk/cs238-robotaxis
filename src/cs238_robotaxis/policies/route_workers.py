"""Route-table rows computed by worker processes, in shared memory.

Why (2026-11-16, author: "Implement the fastest speedups that we can without
decreasing the quality of the simulations"): a profiled S1 morning spent
70% of its wall clock computing route rows, mostly one or two at a time in
the main process while the worker processes sat idle. Here the tables and
each refresh's graph live in shared memory: workers read the graph and write
rows straight into the table, so nothing large is copied between processes,
and they can compute rows ahead while the main process simulates.

The values are unchanged: each row is scipy's Dijkstra from the same sink on
the same graph arrays, exactly as before; only which process computes it,
and when, differs. `tests/policies/test_route_workers.py` checks rows against
the single-process computation bit for bit.

Code that runs in another process does not share this process's state
(AGENTS.md): the graph and tables cross the boundary only as named
shared-memory blocks, described by `SharedArray` and passed with each task.
"""

from __future__ import annotations

# scipy ships no type stubs; only these checks are relaxed, in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
import contextlib
import os
from dataclasses import dataclass
from itertools import count
from multiprocessing.shared_memory import SharedMemory
from typing import Any

import numpy as np

_names = count()


@dataclass(frozen=True)
class SharedArray:
    """A numpy array in a named shared-memory block."""

    name: str
    shape: tuple[int, ...]
    dtype: str

    @staticmethod
    def create(array: np.ndarray) -> tuple[SharedArray, SharedMemory, np.ndarray]:
        """Copy `array` into a new block; return its description, block and view."""
        name = f"cs238_{os.getpid()}_{next(_names)}"
        block = SharedMemory(name=name, create=True, size=max(array.nbytes, 1))
        view = np.ndarray(array.shape, dtype=array.dtype, buffer=block.buf)
        view[...] = array
        return SharedArray(name, tuple(array.shape), array.dtype.str), block, view

    def attach(self) -> tuple[SharedMemory, np.ndarray]:
        """Open the block from another process; return it and an array view."""
        # Spawned workers share the main process's resource tracker, which
        # keeps one record per block name and drops it when the main process
        # unlinks the block; attaching here only repeats that record.
        block = SharedMemory(name=self.name, create=False)
        view = np.ndarray(self.shape, dtype=np.dtype(self.dtype), buffer=block.buf)
        return block, view


@dataclass(frozen=True)
class SharedGraph:
    """A scipy CSR matrix whose three arrays are in shared memory."""

    indptr: SharedArray
    indices: SharedArray
    data: SharedArray
    size: int


@dataclass(frozen=True)
class RowTask:
    """Compute the rows of `destinations` into `table`."""

    graph: SharedGraph
    table: SharedArray
    destinations: np.ndarray
    num_segments: int


# Worker-side caches, keyed by block name. Each worker keeps the two tables
# open, and the graphs of the current and previous refresh (two tables each).
_open_blocks: dict[str, tuple[SharedMemory, np.ndarray]] = {}
_graphs: dict[str, tuple[Any, tuple[str, ...]]] = {}
_MAX_GRAPHS = 4


def _attached(array: SharedArray) -> np.ndarray:
    if array.name not in _open_blocks:
        _open_blocks[array.name] = array.attach()
    return _open_blocks[array.name][1]


def _graph(graph: SharedGraph) -> Any:
    from scipy.sparse import csr_matrix

    key = graph.data.name
    if key not in _graphs:
        while len(_graphs) >= _MAX_GRAPHS:
            _forget(next(iter(_graphs)))
        matrix = csr_matrix(
            (_attached(graph.data), _attached(graph.indices), _attached(graph.indptr)),
            shape=(graph.size, graph.size),
        )
        names = (graph.data.name, graph.indices.name, graph.indptr.name)
        _graphs[key] = (matrix, names)
    return _graphs[key][0]


def _forget(key: str) -> None:
    """Drop an old graph and unmap its blocks (the main process unlinks them)."""
    _, names = _graphs.pop(key)
    for name in names:
        block, view = _open_blocks.pop(name)
        del view
        # A view still alive somewhere keeps the block mapped until exit.
        with contextlib.suppress(BufferError):
            block.close()


def distance_rows(
    graph: Any, destinations: np.ndarray, num_segments: int
) -> np.ndarray:
    """Time from each segment's end to each destination: (len(dest), S) float32."""
    from scipy.sparse.csgraph import dijkstra

    sinks = num_segments + destinations
    return dijkstra(graph, directed=True, indices=sinks)[:, :num_segments].astype(
        np.float32
    )


def compute_rows(task: RowTask) -> int:
    """Worker: write the task's rows into the shared table; return how many."""
    table = _attached(task.table)
    table[task.destinations] = distance_rows(
        _graph(task.graph), task.destinations, task.num_segments
    )
    return len(task.destinations)
