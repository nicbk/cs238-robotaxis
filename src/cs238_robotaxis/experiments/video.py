"""Render a video of one simulated morning, for looking at the simulation.

    uv run --group network-build python -m cs238_robotaxis.experiments.video S1

Simulates from 3:00 a.m. (setup H, S0 or S1, evaluation day 0), draws a frame
every `--every` simulated seconds between `--start` and `--end` (clock
hours), and assembles them with ffmpeg into `data/videos/<name>.mp4`.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import time

from cs238_robotaxis.demand.build import load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.full_day import SETUPS
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.plotting.simulation_frames import FrameRenderer
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.records.cache_key import REPO_ROOT

VIDEO_DIR = REPO_ROOT / "data" / "videos"


def main() -> None:
    """Command line."""
    parser = argparse.ArgumentParser(description="Video of one simulated morning.")
    parser.add_argument("setup", choices=sorted(SETUPS))
    parser.add_argument(
        "--start", type=float, default=6.0, help="first frame, clock hour"
    )
    parser.add_argument(
        "--end", type=float, default=10.0, help="last frame, clock hour"
    )
    parser.add_argument(
        "--every", type=float, default=30.0, help="simulated seconds per frame"
    )
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--routing-workers", type=int, default=2)
    args = parser.parse_args()
    process.configure(args.threads)

    network_config, robotaxis = SETUPS[args.setup]
    network, _ = load_or_build(network_config)
    demand, _ = load_or_fit()
    end_s = (args.end - 3.0) * 3600.0
    config = DayConfig(
        robotaxis=robotaxis,
        day_s=end_s,
        finish_s=0.0,
        routing_workers=args.routing_workers,
    )
    day = ScriptedDay(network, demand, day_seed(0, "eval", 0), config=config)
    hours = f"{args.start:04.1f}-{args.end:04.1f}h"
    name = f"{args.setup}_eval0_{hours}_every{int(args.every)}s"
    frames_dir = VIDEO_DIR / f"{name}_frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    renderer = FrameRenderer(network, frames_dir)
    # Whole seconds: 3.2 h is 719.999... s in floating point.
    start_s = round((args.start - 3.0) * 3600.0)
    every_s = round(args.every)
    began = time.time()
    try:
        while day.sim.time_s < end_s:
            day.step()
            t = round(day.sim.time_s)
            if t >= start_s and (t - start_s) % every_s == 0:
                renderer.render(day)
                if renderer.frames % 40 == 0:
                    clock = t / 3600 + 3
                    wall = time.time() - began
                    print(
                        f"frame {renderer.frames} at sim {clock:5.2f} h, "
                        f"wall {wall:5.0f} s",
                        flush=True,
                    )
    finally:
        day.routing.close()
    video = VIDEO_DIR / f"{name}.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(args.fps),
            "-i",
            str(frames_dir / "frame_%05d.png"),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "23",
            str(video),
        ],
        check=True,
    )
    wall = time.time() - began
    where = video.relative_to(REPO_ROOT)
    print(f"video: {where} ({renderer.frames} frames, {wall:.0f} s)")


if __name__ == "__main__":
    main()
