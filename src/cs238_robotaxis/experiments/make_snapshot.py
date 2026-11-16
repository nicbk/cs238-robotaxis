"""Save the state of a scripted day at a clock time, for windows to start from.

    uv run --group network-build \
        python -m cs238_robotaxis.experiments.make_snapshot S0 --at 7

Runs the setup's scripted day (both policies scripted, as in
experiments/full_day.py) from 3:00 a.m. to the given hour and saves it to
`data/snapshots/<setup>_<namespace><index>_<HHMM>.pkl`, with a JSON record
beside it (code version, network and demand keys, seed, wall clock). An
existing snapshot with the same record is reused, not recomputed.

`--check-until HOUR` also verifies resuming (design review item 14,
research/learning-methods/l-b-experiments.md): the saved day keeps running
to HOUR, a second day is loaded from the file and run to HOUR, and their
trip ledgers and vehicle arrays must be identical; the result is added to
the record.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import time
from pathlib import Path

import numpy as np

from cs238_robotaxis.demand.build import DEFAULT as DEMAND_DEFAULT
from cs238_robotaxis.demand.build import demand_key, load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.full_day import SETUPS, THREADS
from cs238_robotaxis.network.build import load_or_build, network_key
from cs238_robotaxis.policies import snapshot
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.records.cache_key import REPO_ROOT, code_version
from cs238_robotaxis.simulation.config import SimulationConfig

DAY_START_HOUR = 3.0  # the simulated day starts at 3:00 a.m.
SNAPSHOTS = REPO_ROOT / "data" / "snapshots"
WALL_LIMIT_S = 3 * 3600.0  # hard stop for each run


def clock_s(hour: float) -> float:
    """Simulation seconds at a clock hour (7.5 means 7:30 a.m.)."""
    return (hour - DAY_START_HOUR) * 3600.0


def snapshot_path(setup: str, namespace: str, index: int, hour: float) -> Path:
    """Where the snapshot of that day at that hour lives."""
    hhmm = f"{int(hour):02d}{round((hour % 1) * 60):02d}"
    return SNAPSHOTS / f"{setup}_{namespace}{index}_{hhmm}.pkl"


def main() -> None:
    """Command line: see the module docstring."""
    parser = argparse.ArgumentParser(description="Save a scripted day at a clock time.")
    parser.add_argument("setup", choices=sorted(SETUPS))
    parser.add_argument("--at", type=float, required=True, help="clock hour")
    parser.add_argument("--namespace", default="eval", choices=("eval", "train"))
    parser.add_argument("--day", type=int, default=0, help="day index")
    parser.add_argument("--check-until", type=float, default=None)
    args = parser.parse_args()

    process.configure(THREADS)
    network_config, robotaxis = SETUPS[args.setup]
    seed = day_seed(0, args.namespace, args.day)
    path = snapshot_path(args.setup, args.namespace, args.day, args.at)
    record = {
        "setup": args.setup,
        "namespace": args.namespace,
        "day": args.day,
        "day_seed": seed,
        "clock_hour": args.at,
        "code": code_version(),
        "network_key": network_key(network_config),
        "demand_key": demand_key(DEMAND_DEFAULT),
        "day_config": dataclasses.asdict(DayConfig(robotaxis=robotaxis)),
        "simulation_config": dataclasses.asdict(SimulationConfig()),
    }
    record_path = Path(str(path) + ".json")
    if path.exists() and record_path.exists() and args.check_until is None:
        saved = json.loads(record_path.read_text())
        if all(saved.get(k) == v for k, v in record.items()):
            print(f"reusing {path}")
            return

    network, _ = load_or_build(network_config)
    demand, _ = load_or_fit()
    day = ScriptedDay(
        network, demand, seed, SimulationConfig(), DayConfig(robotaxis=robotaxis)
    )
    began = time.time()
    try:
        snapshot.advance(day, clock_s(args.at), WALL_LIMIT_S, progress=True)
        record["warm_up_wall_clock_s"] = round(time.time() - began, 1)
        snapshot.save(day, path, record)
        print(f"saved {path} ({path.stat().st_size / 1e6:.0f} MB)", flush=True)
        if args.check_until is None:
            return
        until = clock_s(args.check_until)
        began = time.time()
        snapshot.advance(day, until, WALL_LIMIT_S)
        continuous_s = time.time() - began
        expected_trips, expected_vehicles = day.ledger.frame(), _vehicles(day)
    finally:
        day.routing.close()

    began = time.time()
    resumed = snapshot.load(path)
    try:
        snapshot.advance(resumed, until, WALL_LIMIT_S)
    finally:
        resumed.routing.close()
    resumed_s = time.time() - began
    trips_equal = resumed.ledger.frame().equals(expected_trips)
    vehicles = _vehicles(resumed)
    vehicles_equal = all(
        np.array_equal(vehicles[k], expected_vehicles[k]) for k in vehicles
    )
    record["resume_check"] = {
        "until_clock_hour": args.check_until,
        "trips": len(expected_trips),
        "trips_equal": trips_equal,
        "vehicles_equal": vehicles_equal,
        "continuous_wall_clock_s": round(continuous_s, 1),
        "resumed_wall_clock_s": round(resumed_s, 1),
    }
    info = json.loads(record_path.read_text())
    info["resume_check"] = record["resume_check"]
    record_path.write_text(json.dumps(info, indent=1))
    print(json.dumps(record["resume_check"]), flush=True)
    if not (trips_equal and vehicles_equal):
        raise SystemExit("resumed day differs from the uninterrupted day")


def _vehicles(day: ScriptedDay) -> dict[str, np.ndarray]:
    sim = day.sim
    return {
        "state": sim.vehicle_state.numpy(),
        "segment": sim.vehicle_segment.numpy(),
        "uid": sim.vehicle_uid.numpy(),
        "ready": sim.vehicle_ready_s.numpy(),
        "estimate": sim.segment_travel_estimate_s.numpy(),
        "taxi_state": day.taxi_state,
        "taxi_slot": day.taxi_slot,
    }


if __name__ == "__main__":
    main()
