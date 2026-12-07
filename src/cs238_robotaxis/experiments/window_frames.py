r"""Map frames of a 7-8 a.m. window at chosen clock times, for figures.

    uv run python -m cs238_robotaxis.experiments.window_frames S1 \\
        --policy aligned --at 7.25 7.5 7.75

Starts from the same saved 7:00 a.m. state as `dispatch_window.py`, with the
same window settings and dispatcher (scripted, or learned with the recorded
belief and a 3 min parking time), steps to each requested clock time and
draws a frame there with `plotting/simulation_frames.py`, and saves the
vehicles' positions and kinds (`vehicles_<hour>h.npz`) for redrawing. Frames go to
`data/results/report/frames/<setup>_<policy>/`. Only pictures: the
reported numbers come from `dispatch_window.py`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.dispatch_window import (
    END_HOUR,
    RECORDED_BELIEFS,
    ROUTING_WORKERS,
    START_HOUR,
)
from cs238_robotaxis.experiments.full_day import SETUPS, THREADS
from cs238_robotaxis.experiments.make_snapshot import clock_s, snapshot_path
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.network.road_network import SegmentKind
from cs238_robotaxis.plotting.simulation_frames import FrameRenderer, vehicle_positions
from cs238_robotaxis.policies import predictive_dispatch, snapshot
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.records.cache_key import REPO_ROOT

FRAMES = REPO_ROOT / "data" / "results" / "report" / "frames"
PARKING_S = 180.0
WALL_LIMIT_S = 1800.0


def main() -> None:
    """Command line: see the module docstring."""
    parser = argparse.ArgumentParser(description="Frames of a dispatch window.")
    parser.add_argument("setup", choices=("S0", "S1", "L"))
    parser.add_argument("--policy", choices=("scripted", "aligned"), required=True)
    parser.add_argument(
        "--print-width",
        type=float,
        default=None,
        help="draw each frame at this printed width (inches), for reports",
    )
    parser.add_argument("--at", type=float, nargs="+", required=True, help="hours")
    args = parser.parse_args()

    process.configure(THREADS)
    source = snapshot_path(args.setup, "eval", 0, START_HOUR)
    saved: dict[str, Any] = json.loads(Path(str(source) + ".json").read_text())
    fields: dict[str, Any] = {**saved["day_config"], "routing_workers": ROUTING_WORKERS}
    config = snapshot.window_config(DayConfig(**fields), clock_s(END_HOUR))
    if args.policy == "scripted":
        day: ScriptedDay = snapshot.load(source, config)
    else:
        day = snapshot.load(source, config, predictive_dispatch.PredictiveDay)
        assert isinstance(day, predictive_dispatch.PredictiveDay)
        belief_name = "S0" if args.setup == "S0" else "S1"
        beta, sigma, legs = RECORDED_BELIEFS[belief_name]
        belief = predictive_dispatch.TravelTimeBelief.from_recorded(beta, sigma, legs)
        day.configure("aligned", belief, seed=0, parking_s=PARKING_S)
    network, _ = load_or_build(SETUPS[args.setup][0])
    out = FRAMES / f"{args.setup}_{args.policy}"
    if args.print_width is not None:
        out = out.with_name(out.name + "_print")
    renderer = FrameRenderer(network, out, print_width_in=args.print_width)
    try:
        for hour in sorted(args.at):
            snapshot.advance(day, clock_s(hour), WALL_LIMIT_S)
            renderer.render(day)
            # The positions as data too, for redrawing at other sizes.
            xy, cars, empty, carrying, segment = vehicle_positions(
                day, renderer.start, renderer.end
            )
            in_tunnel = network.segment_kind[segment] == int(SegmentKind.TUNNEL)
            np.savez_compressed(
                out / f"vehicles_{hour:.2f}h.npz",
                xy_km=xy,
                car=cars,
                empty=empty,
                carrying=carrying,
                in_tunnel=in_tunnel,
            )
            print(f"frame at {hour:.2f} h", flush=True)
    finally:
        day.routing.close()


if __name__ == "__main__":
    main()
