"""One full simulated weekday with scripted policies, measured and recorded.

Feature full-day-cpu-run. Run, for setup H, S0 or S1
(research/evaluation/comparisons.md):

    uv run --group network-build python -m cs238_robotaxis.experiments.full_day H

The result is stored in `data/results/full_day/<cache key>/`, with
`record.json` written last, and uploaded to the results repository; asking
for the same run again returns the stored result. A run stopped by its wall
limit is kept in `<cache key>.timeout/` instead, is not uploaded, and does not
count as the result: asking again runs it again. Outputs: `trips.parquet`
(one row per trip), `segment_speeds.parquet` (traversals per segment in the
AM and PM peak windows), `cmp_comparison.csv` (simulated against measured CMP
speeds), `summary.json`, `progress.log`, and `record.json`.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import platform
import shutil
import sys
import time
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from cs238_robotaxis.demand.build import DEFAULT as DEMAND_DEFAULT
from cs238_robotaxis.demand.build import demand_key, load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.evaluation import cmp_speeds
from cs238_robotaxis.evaluation import sources as eval_sources
from cs238_robotaxis.experiments import process
from cs238_robotaxis.network.build import load_or_build, network_key
from cs238_robotaxis.network.config import DEFAULT as WITH_TUNNELS
from cs238_robotaxis.network.config import (
    LOOP_PORTALS,
    NO_TUNNELS,
    NetworkBuildConfig,
)
from cs238_robotaxis.network.sources import fetch
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.policies.trips import TripMode
from cs238_robotaxis.records.cache_key import (
    REPO_ROOT,
    cache_key,
    code_version,
    file_sha256,
)
from cs238_robotaxis.records.write_once import publish, scratch_dir
from cs238_robotaxis.simulation.config import SimulationConfig
from cs238_robotaxis.simulation.simulator import VehicleState

RESULTS_DIR = REPO_ROOT / "data" / "results" / "full_day"

# Setups with scripted policies (comparisons.md decision 1).
SETUPS: dict[str, tuple[NetworkBuildConfig, bool]] = {
    "H": (NO_TUNNELS, False),  # every human drives
    "S0": (NO_TUNNELS, True),  # scripted robotaxis, no tunnels
    "S1": (WITH_TUNNELS, True),  # scripted robotaxis, tunnels and portal priority
    # The tunnel closed into a loop with side portals (author, 2026-12-04).
    "L": (
        dataclasses.replace(WITH_TUNNELS, tunnel_loop=True, portals=LOOP_PORTALS),
        True,
    ),
}

# PyTorch threads for the simulator (experiments/process.py); routing has its
# own worker processes (DayConfig.routing_workers).
THREADS = 2

# CMP peak windows (metrics.md), in simulation seconds (0 s = 3:00 a.m.).
WINDOWS = {"am": (4.0 * 3600, 6.0 * 3600), "pm": (13.5 * 3600, 15.5 * 3600)}


@dataclass(frozen=True)
class FullDayConfig:
    """What to run. Changing anything here makes a new result."""

    setup: str
    day_namespace: str = "eval"
    day_index: int = 0
    run_seed: int = 0
    day_hours: float = 24.0


class PeakSpeedMeter:
    """Traversal counts and times per segment in each CMP window."""

    def __init__(self, segments: int) -> None:
        """Start empty."""
        self.time_sum = {w: np.zeros(segments) for w in WINDOWS}
        self.count = {w: np.zeros(segments, dtype=np.int64) for w in WINDOWS}
        self.peak_on_road = 0
        self.peak_on_road_s = 0.0

    def __call__(self, day: ScriptedDay) -> None:
        """Called after each step."""
        t = day.sim.time_s - day.sim.config.step_s  # the step just simulated
        for name, (start, end) in WINDOWS.items():
            if start <= t < end:
                seg = day.sim.last_departed_segment.numpy()
                np.add.at(
                    self.time_sum[name], seg, day.sim.last_departed_duration_s.numpy()
                )
                np.add.at(self.count[name], seg, 1)
        if int(t) % 60 == 0:
            on = day.sim.count(VehicleState.TRAVELLING) + day.sim.count(
                VehicleState.QUEUED
            )
            if on > self.peak_on_road:
                self.peak_on_road, self.peak_on_road_s = on, t


def run(config: FullDayConfig, wall_limit_s: float, upload: bool) -> Path:
    """Run (or return the stored) full day for `config`."""
    network_config, robotaxis = SETUPS[config.setup]
    sim_config = SimulationConfig()
    day_config = DayConfig(robotaxis=robotaxis, day_s=config.day_hours * 3600.0)
    seed = day_seed(config.run_seed, config.day_namespace, config.day_index)
    inputs = {
        "network": network_key(network_config),
        "demand": demand_key(DEMAND_DEFAULT),
        **{p.name: p.sha256 for p in eval_sources.ALL_INPUTS},
    }
    material = {
        "run": dataclasses.asdict(config),
        "day": dataclasses.asdict(day_config),
        "simulation": dataclasses.asdict(sim_config),
        "day_seed": seed,
    }
    key = cache_key("full_day", material, inputs)
    # Captured at launch: the record must name the code the run started with,
    # even if the working tree changes while it runs.
    launched_code = code_version()
    directory = RESULTS_DIR / key
    if (directory / "record.json").exists():
        return directory

    partial = scratch_dir(directory)
    timed_out = directory.with_name(directory.name + ".timeout")
    network, _ = load_or_build(network_config)
    demand, _ = load_or_fit(DEMAND_DEFAULT)
    started = time.time()
    day = ScriptedDay(network, demand, seed, sim_config, day_config)
    meter = PeakSpeedMeter(network.num_segments)
    log = (partial / "progress.log").open("w")

    def on_step(d: ScriptedDay) -> None:
        meter(d)
        if int(d.sim.time_s) % 900 == 0:
            print(d.progress_line(started), file=log, flush=True)

    result = day.run(on_step=on_step, wall_limit_s=wall_limit_s)
    log.close()

    trips = result.trips
    trips.to_parquet(partial / "trips.parquet")
    speeds = pd.DataFrame(
        {
            f"{w}_{k}": v[w]
            for w in WINDOWS
            for k, v in (("time_sum_s", meter.time_sum), ("count", meter.count))
        }
    )
    speeds.to_parquet(partial / "segment_speeds.parquet")
    comparison = _cmp_comparison(network, meter)
    comparison.to_csv(partial / "cmp_comparison.csv")
    summary = _summary(trips, comparison, meter, result.end_time_s)
    # Vehicles moved by releasing locked rings (simulation/rings.py).
    summary["ring_releases"] = day.sim.ring_releases
    (partial / "summary.json").write_text(
        json.dumps(_no_nan(summary), indent=1, allow_nan=False)
    )

    record = {
        "stage": "full_day",
        "key": key,
        "config": material,
        "inputs": inputs,
        "code": launched_code,
        "uv_lock_sha256": file_sha256(REPO_ROOT / "uv.lock"),
        "packages": {
            n: metadata.version(n) for n in ("torch", "numpy", "scipy", "pandas")
        },
        "python": sys.version,
        "platform": platform.platform(),
        "cpus": os.cpu_count(),
        "torch_threads": torch.get_num_threads(),
        "wall_clock_s": round(result.wall_clock_s, 1),
        "routing_wall_clock_s": round(result.routing_wall_clock_s, 1),
        "routing_refreshes": result.routing_refreshes,
        "simulated_end_s": result.end_time_s,
        "wall_limit_s": wall_limit_s,
        "status": result.status,
        "cost_usd": 0.0,  # this session's CPU
    }
    (partial / "record.json").write_text(json.dumps(record, indent=1))
    if result.status != "complete":
        # Not the result of this config: kept for inspection, never returned.
        shutil.rmtree(timed_out, ignore_errors=True)
        partial.rename(timed_out)
        return timed_out
    publish(partial, directory)
    if upload:
        from cs238_robotaxis.records.results_store import upload_run

        url = upload_run(directory, "full_day")
        (directory / "uploaded_to.txt").write_text(url + "\n")
    return directory


def _cmp_comparison(network: Any, meter: PeakSpeedMeter) -> pd.DataFrame:
    match = cmp_speeds.match_cmp_segments(network, fetch(eval_sources.CMP_SEGMENTS))
    measured = cmp_speeds.measured_speeds(
        fetch(eval_sources.CMP_SPEEDS_2015),
        fetch(eval_sources.CMP_SPEEDS_2025_AM),
        fetch(eval_sources.CMP_SPEEDS_2025_PM),
    )
    coverage = [
        float(network.segment_length_m[m].sum()) / length if len(m) else 0.0
        for m, length in zip(match.members, match.length_m, strict=True)
    ]
    frame = pd.DataFrame(
        {"cmp_id": match.cmp_id, "name": match.name, "coverage": coverage}
    ).set_index("cmp_id")
    for w in WINDOWS:
        frame[f"{w}_simulated"] = cmp_speeds.simulated_cmp_speeds_mph(
            match, network, meter.time_sum[w], meter.count[w]
        )
    return frame.join(measured)


def _summary(
    trips: pd.DataFrame, comparison: pd.DataFrame, meter: PeakSpeedMeter, end_s: float
) -> dict[str, Any]:
    travelled = trips[trips["mode"] != int(TripMode.NO_TRAVEL)]
    done = travelled[travelled["arrival_s"] >= 0]
    door = done["arrival_s"] - done["request_s"]
    hour = ((done["request_s"] // 3600 + 3) % 24).astype(int)
    by_robotaxi = done[done["mode"] == int(TripMode.ROBOTAXI)]
    good = comparison[(comparison["coverage"] >= 0.8) & (comparison["coverage"] <= 1.2)]
    cmp: dict[str, Any] = {}
    for w in WINDOWS:
        rows = good[good[f"{w}_simulated"].notna()]
        cmp[w] = {
            "segments": len(rows),
            "simulated_mean_mph": float(rows[f"{w}_simulated"].mean()),
            "measured_2015_mean_mph": float(rows[f"{w}_2015"].mean()),
            "measured_2025_mean_mph": float(rows[f"{w}_2025"].mean()),
            "median_ratio_to_2015": float(
                (rows[f"{w}_simulated"] / rows[f"{w}_2015"]).median()
            ),
        }
    return {
        "trips_requested": len(trips),
        "trips_travelled": len(travelled),
        "trips_unfinished": int((travelled["arrival_s"] < 0).sum()),
        "by_mode": {
            mode.name: int((trips["mode"] == int(mode)).sum()) for mode in TripMode
        },
        "denied": int(trips["denied"].sum()),
        "cancelled": int(trips["cancelled"].sum()),
        "no_robotaxi_free": int(trips["no_robotaxi_free"].sum()),
        "used_tunnel": int(trips["used_tunnel"].sum()),
        "door_to_door_mean_s": float(door.mean()),
        "door_to_door_median_s": float(door.median()),
        "door_to_door_mean_s_by_request_hour": {
            h: float(door[hour == h].mean())
            for h in range(24)
            if bool((hour == h).any())
        },
        "robotaxi_wait_mean_s": float(
            (by_robotaxi["pickup_s"] - by_robotaxi["request_s"]).mean()
        )
        if len(by_robotaxi)
        else None,
        "peak_vehicles_on_road": meter.peak_on_road,
        "peak_vehicles_on_road_clock_hour": (meter.peak_on_road_s / 3600 + 3) % 24,
        "simulated_end_s": end_s,
        "cmp_speed_check": cmp,
    }


def _no_nan(value: Any) -> Any:
    """Replace NaN with None, so the summary is strict JSON."""
    if isinstance(value, float) and value != value:
        return None
    if isinstance(value, dict):
        return {k: _no_nan(v) for k, v in value.items()}  # pyright: ignore[reportUnknownVariableType]
    return value


def main() -> None:
    """Command line: one setup, one day."""
    parser = argparse.ArgumentParser(description="One full simulated weekday.")
    parser.add_argument("setup", choices=sorted(SETUPS))
    parser.add_argument("--day-index", type=int, default=0)
    parser.add_argument(
        "--day-hours", type=float, default=24.0, help="shorter for a trial"
    )
    parser.add_argument("--wall-limit-hours", type=float, default=3.0)
    parser.add_argument("--threads", type=int, default=THREADS)
    parser.add_argument("--no-upload", action="store_true")
    args = parser.parse_args()
    process.configure(args.threads)
    config = FullDayConfig(
        setup=args.setup, day_index=args.day_index, day_hours=args.day_hours
    )
    directory = run(
        config, wall_limit_s=args.wall_limit_hours * 3600.0, upload=not args.no_upload
    )
    print(f"result: {directory.relative_to(REPO_ROOT)}")
    print((directory / "summary.json").read_text())


if __name__ == "__main__":
    main()
