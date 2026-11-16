"""Time a scripted day and save its trip ledger, to check speed-ups change nothing.

    uv run --group network-build python -u research/simulation/evidence/bench_day.py S1 4.5 OUT_DIR [--profile]

Runs setup S1 (or H, S0) on evaluation day 0 from 3:00 a.m. for the given
number of simulated hours, with no finishing time, exactly as
experiments/full_day.py would (same seeds and configs). Writes to OUT_DIR:
`trips.parquet` (the whole ledger), `vehicles.npz` (the simulator's vehicle
arrays at the end), `timing.json` (wall clock, routing time) and, with
--profile, `profile.txt` (cProfile, top functions by cumulative and own time).
Two runs of the same code give identical files; a speed-up that changes
nothing gives identical files too. Not project code (README.md here).
"""

from __future__ import annotations

# pyright: basic
import cProfile
import io
import json
import pstats
import sys
import time
from pathlib import Path

import numpy as np

from cs238_robotaxis.demand.build import load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.full_day import SETUPS, THREADS
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.simulation.config import SimulationConfig


def main() -> None:
    """Command line: setup, simulated hours, output folder, optional --profile."""
    setup, hours, out = sys.argv[1], float(sys.argv[2]), Path(sys.argv[3])
    profile = "--profile" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    process.configure(THREADS)
    network_config, robotaxis = SETUPS[setup]
    network, _ = load_or_build(network_config)
    demand, _ = load_or_fit()
    config = DayConfig(robotaxis=robotaxis, day_s=hours * 3600.0, finish_s=0.0)
    day = ScriptedDay(
        network, demand, day_seed(0, "eval", 0), SimulationConfig(), config
    )
    profiler = cProfile.Profile() if profile else None
    began = time.time()
    if profiler:
        profiler.enable()
    result = day.run()
    if profiler:
        profiler.disable()
    wall = time.time() - began
    result.trips.to_parquet(out / "trips.parquet")
    sim = day.sim
    np.savez(
        out / "vehicles.npz",
        state=sim.vehicle_state.numpy(),
        segment=sim.vehicle_segment.numpy(),
        movement=sim.vehicle_movement.numpy(),
        uid=sim.vehicle_uid.numpy(),
        ready=sim.vehicle_ready_s.numpy(),
        estimate=sim.segment_travel_estimate_s.numpy(),
    )
    timing = {
        "setup": setup,
        "hours": hours,
        "wall_clock_s": round(wall, 1),
        "routing_wall_clock_s": round(result.routing_wall_clock_s, 1),
        "rows_computed": day.routing.rows_computed,
        "ring_releases": sim.ring_releases,
        "trips": len(result.trips),
    }
    (out / "timing.json").write_text(json.dumps(timing, indent=1))
    print(json.dumps(timing))
    if profiler:
        text = io.StringIO()
        for key in ("cumulative", "tottime"):
            pstats.Stats(profiler, stream=text).sort_stats(key).print_stats(35)
        (out / "profile.txt").write_text(text.getvalue())


if __name__ == "__main__":
    main()
