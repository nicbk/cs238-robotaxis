"""Why do queues stop draining at realistic demand? A diagnostic run.

    uv run --group network-build python -u research/simulation/evidence/gridlock_probe.py H 9.5

Simulates setup H (or S0, S1) on evaluation day 0 from 3:00 a.m. up to the
given clock hour and, every 5 simulated minutes, records why each queued
vehicle is not moving:

- `blocked_full`: the segment its movement leads to has no room left;
- `red`: the light is red (target has room);
- `two_way_minor`, `all_way`: waiting at a stop sign (target has room);
- `other`: target has room and no control holds it (should drain soon).

It also builds the "waits-for" graph (segment s -> segment t when vehicles
queued on s want t and t is full) and reports its strongly connected
components: a component of more than one segment is a ring of full streets
each waiting on the next, which only a vehicle leaving the ring can break.

And it counts the segments each vehicle has driven (hops), to see whether
vehicles circle. Outputs in data/diagnostics/gridlock/<setup>_<hour>/:
snapshots.csv, final_queued.parquet (one row per queued vehicle at the end),
and blocked_map.png. Not project code (README.md in this folder).
"""

from __future__ import annotations

# pyright: basic
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from matplotlib.collections import LineCollection
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from cs238_robotaxis.demand.build import load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.full_day import SETUPS
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.network.road_network import JunctionControl
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.policies.trips import TripMode
from cs238_robotaxis.records.cache_key import REPO_ROOT
from cs238_robotaxis.simulation.simulator import VehicleState

EVERY_S = 300


class HopCounter:
    """Segments driven per vehicle slot, reset when a slot gets a new vehicle."""

    def __init__(self) -> None:
        """Start empty."""
        self.uid = np.zeros(0, dtype=np.int64)
        self.segment = np.zeros(0, dtype=np.int64)
        self.hops = np.zeros(0, dtype=np.int64)
        self.since = np.zeros(0)

    def update(self, day: ScriptedDay) -> None:
        """Called after every step."""
        sim = day.sim
        uid = sim.vehicle_uid.numpy()
        segment = sim.vehicle_segment.numpy()
        n = len(uid)
        if len(self.uid) < n:
            grow = n - len(self.uid)
            self.uid = np.concatenate([self.uid, np.full(grow, -2)])
            self.segment = np.concatenate([self.segment, np.full(grow, -1)])
            self.hops = np.concatenate([self.hops, np.zeros(grow, np.int64)])
            self.since = np.concatenate([self.since, np.zeros(grow)])
        new = uid != self.uid
        self.hops[new] = 0
        self.since[new] = sim.time_s
        moved = ~new & (segment != self.segment)
        self.hops[moved] += 1
        self.uid, self.segment = uid.copy(), segment.copy()


def classify(day: ScriptedDay) -> pd.DataFrame:
    """One row per queued vehicle: segment, target, why it waits, how long."""
    sim, net = day.sim, day.net
    t = sim.time_s
    state = sim.vehicle_state
    queued = torch.nonzero(state == int(VehicleState.QUEUED)).flatten()
    on_road = (state == int(VehicleState.TRAVELLING)) | (
        state == int(VehicleState.QUEUED)
    )
    occupancy = torch.bincount(sim.vehicle_segment[on_road], minlength=net.num_segments)
    space = (net.segment_storage - occupancy).numpy()
    movement = sim.vehicle_movement[queued]
    segment = net.movement_from[movement].numpy()
    target = net.movement_to[movement].numpy()
    junction = net.segment_to[movement.new_tensor(segment)].numpy()
    control = net.junction_control.numpy()[junction]
    stopped = net.segment_stop.numpy()[segment]
    green = sim.signals.green(t).numpy()[segment]
    signalled = sim.signals.segment_signal.numpy()[segment] >= 0

    reason = np.full(len(queued), "other", dtype=object)
    reason[(control == int(JunctionControl.ALL_WAY_STOP)) & stopped] = "all_way"
    reason[(control == int(JunctionControl.TWO_WAY_STOP)) & stopped] = "two_way_minor"
    reason[signalled & ~green] = "red"
    reason[space[target] <= 0] = "blocked_full"
    waited = t - sim.vehicle_ready_s[queued].numpy()
    return pd.DataFrame(
        {
            "slot": queued.numpy(),
            "segment": segment,
            "target": target,
            "junction": junction,
            "control": control,
            "reason": reason,
            "waited_s": waited,
            "segment_full": space[segment] <= 0,
        }
    )


def rings(frame: pd.DataFrame, num_segments: int) -> tuple[np.ndarray, np.ndarray]:
    """Segments in waits-for cycles: (label per segment, size of its component)."""
    blocked = frame[frame["reason"] == "blocked_full"]
    edges = blocked[["segment", "target"]].drop_duplicates().to_numpy()
    graph = csr_matrix(
        (np.ones(len(edges)), (edges[:, 0], edges[:, 1])),
        shape=(num_segments, num_segments),
    )
    _, label = connected_components(graph, directed=True, connection="strong")
    size = np.bincount(label, minlength=label.max() + 1)[label]
    return label, size


def snapshot(day: ScriptedDay, hops: HopCounter, departed: int) -> dict[str, float]:
    """One row of snapshots.csv."""
    sim = day.sim
    frame = classify(day)
    _, size = rings(frame, day.net.num_segments)
    in_ring = size[frame["segment"].to_numpy()] > 1
    mode = day.ledger.column("mode")
    arrival = day.ledger.column("arrival_s")
    travelled = mode != int(TripMode.NO_TRAVEL)
    state = sim.vehicle_state.numpy()
    on = (state == int(VehicleState.TRAVELLING)) | (state == int(VehicleState.QUEUED))
    on_hops = hops.hops[: len(state)][on]
    on_age = sim.time_s - hops.since[: len(state)][on]
    row: dict[str, float] = {
        "clock_h": sim.time_s / 3600 + 3,
        "entering": int((state == int(VehicleState.ENTERING)).sum()),
        "travelling": int((state == int(VehicleState.TRAVELLING)).sum()),
        "queued": len(frame),
        "trips_started": int(travelled.sum()),
        "trips_finished": int((travelled & (arrival >= 0)).sum()),
        "departures_last_5min": departed,
        "segments_in_rings": int((size > 1).sum()),
        "largest_ring": int(size.max()) if len(size) else 0,
        "queued_in_rings": int(in_ring.sum()),
        "hops_p50": float(np.median(on_hops)) if len(on_hops) else 0.0,
        "hops_p99": float(np.percentile(on_hops, 99)) if len(on_hops) else 0.0,
        "on_road_age_p50_s": float(np.median(on_age)) if len(on_age) else 0.0,
        "on_road_age_p99_s": float(np.percentile(on_age, 99)) if len(on_age) else 0.0,
    }
    for reason in ("blocked_full", "red", "two_way_minor", "all_way", "other"):
        part = frame[frame["reason"] == reason]
        row[f"q_{reason}"] = len(part)
        row[f"wait_p90_s_{reason}"] = (
            float(part["waited_s"].quantile(0.9)) if len(part) else 0.0
        )
    return row


def blocked_map(day: ScriptedDay, network, frame: pd.DataFrame, path: Path) -> None:
    """Segments coloured by the main reason their vehicles wait."""
    _, size = rings(frame, day.net.num_segments)
    x, y = network.junction_x_m / 1000, network.junction_y_m / 1000
    start = np.stack([x[network.segment_from], y[network.segment_from]], 1)
    end = np.stack([x[network.segment_to], y[network.segment_to]], 1)
    lines = np.stack([start, end], 1)
    fig, ax = plt.subplots(figsize=(11, 11), dpi=100)
    ax.add_collection(LineCollection(list(lines), colors="#d9dde3", linewidths=0.4))
    top = frame.groupby("segment")["reason"].agg(lambda r: r.value_counts().index[0])
    colours = {
        "red": "#2f80ed",
        "two_way_minor": "#27ae60",
        "all_way": "#9b51e0",
        "other": "#828282",
        "blocked_full": "#f2994a",
    }
    for reason, colour in colours.items():
        segs = top.index[top == reason].to_numpy()
        if len(segs):
            ax.add_collection(
                LineCollection(list(lines[segs]), colors=colour, linewidths=1.2)
            )
    ring = np.flatnonzero(size > 1)
    if len(ring):
        ax.add_collection(
            LineCollection(list(lines[ring]), colors="#d0021b", linewidths=2.0)
        )
    handles = [
        plt.Line2D([], [], color=c, lw=2, label=f"waiting: {r}")
        for r, c in colours.items()
    ]
    handles.append(
        plt.Line2D([], [], color="#d0021b", lw=2, label="in a ring of full streets")
    )
    ax.legend(handles=handles, loc="lower left")
    ax.set_title(f"Why queued vehicles wait, {day.sim.time_s / 3600 + 3:.2f} h")
    ax.autoscale()
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Command line: setup and last clock hour."""
    setup, until_clock_h = sys.argv[1], float(sys.argv[2])
    process.configure(2)
    network_config, robotaxis = SETUPS[setup]
    network, _ = load_or_build(network_config)
    demand, _ = load_or_fit()
    end_s = (until_clock_h - 3.0) * 3600
    config = DayConfig(robotaxis=robotaxis, day_s=end_s, finish_s=0.0)
    day = ScriptedDay(network, demand, day_seed(0, "eval", 0), config=config)
    out = REPO_ROOT / "data" / "diagnostics" / "gridlock" / f"{setup}_{until_clock_h}"
    out.mkdir(parents=True, exist_ok=True)
    hops = HopCounter()
    rows: list[dict[str, float]] = []
    departed = 0
    began = time.time()
    try:
        while day.sim.time_s < end_s:
            day.step()
            hops.update(day)
            departed += len(day.sim.last_departed_segment)
            if round(day.sim.time_s) % EVERY_S == 0:
                rows.append(snapshot(day, hops, departed))
                departed = 0
                pd.DataFrame(rows).to_csv(out / "snapshots.csv", index=False)
                r = rows[-1]
                print(
                    f"{r['clock_h']:5.2f} h wall {time.time() - began:5.0f} s | "
                    f"travelling {r['travelling']:6.0f} queued {r['queued']:6.0f} "
                    f"(full {r['q_blocked_full']:6.0f}, in rings "
                    f"{r['queued_in_rings']:6.0f}, largest ring "
                    f"{r['largest_ring']:4.0f}) | finished {r['trips_finished']:7.0f}"
                    f"/{r['trips_started']:7.0f}",
                    flush=True,
                )
    finally:
        day.routing.close()
    frame = classify(day)
    frame["hops"] = hops.hops[frame["slot"].to_numpy()]
    frame.to_parquet(out / "final_queued.parquet")
    blocked_map(day, network, frame, out / "blocked_map.png")
    print(f"wrote {out.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
