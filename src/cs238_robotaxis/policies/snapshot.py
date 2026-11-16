"""Save a simulated day at some time, and resume it from there.

Why (research/learning-methods/training-schedule.md, decision 8; design
review items 4 and 14 in l-b-experiments.md): training and evaluation
windows start from the state of a day at, say, 7:00 a.m., without simulating
the hours before each time. A resumed day must continue exactly as the
uninterrupted day would: `tests/policies/test_snapshot.py` checks that bit
for bit on a small network, and the S0 check (l-b-experiments.md, plan) on
the city.

What is saved: every attribute of the `ScriptedDay` (the simulator's
tensors, the trip ledger, the robotaxi arrays, depot idle lists, the
requests drawn ahead) and the demand sampler with its random generator's
state. What is not: the routing tables, whose worker processes and shared
memory belong to the process that made them (AGENTS.md, "Code that runs
elsewhere does not share your state"). On resume, fresh tables are refreshed
from the estimates of the last refresh, at the time of the last refresh.
Every row is a pure function of those estimates (routing.py), so the
rebuilt tables give the same answers as the old ones did.
"""

from __future__ import annotations

import dataclasses
import json
import pickle
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from cs238_robotaxis.demand.sampler import DemandSampler
from cs238_robotaxis.policies.routing import RoutingTables
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.policies.trips import TripMode

FORMAT = 1  # bump when the saved layout changes


def advance(
    day: ScriptedDay,
    until_s: float,
    wall_limit_s: float | None = None,
    progress: bool = False,
) -> None:
    """Step `day` until its clock reaches `until_s` (simulation seconds).

    The clock counts from the day's start (3:00 a.m.), so 7:00 a.m. is
    14,400 s. The routing workers keep running: the day can be saved, or
    stepped further.

    Raises:
        TimeoutError: past `wall_limit_s` of wall clock (a hard stop).
    """
    started = last_report = time.time()
    while day.sim.time_s < until_s:
        if wall_limit_s is not None and time.time() - started > wall_limit_s:
            raise TimeoutError(f"stopped at {day.sim.time_s} s of {until_s} s")
        day.step()
        if progress and time.time() - last_report > 60:
            last_report = time.time()
            print(day.progress_line(started), flush=True)


def save(day: ScriptedDay, path: Path, record: dict[str, Any] | None = None) -> None:
    """Write the day's state to `path` (one pickle) and `record` beside it.

    The record (`<path>.json`) should name what produced the state: code
    version, setup, seed and time.
    """
    state = dict(day.__dict__)
    del state["routing"]
    sampler = dict(day.sampler.__dict__)
    generator: torch.Generator = sampler.pop("_generator")
    payload = {
        "format": FORMAT,
        "day": {k: v for k, v in state.items() if k != "sampler"},
        "sampler": sampler,
        "generator_state": generator.get_state(),
        "refreshed_at_s": day.routing.refreshed_at_s,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".partial")
    with partial.open("wb") as f:
        pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)
    partial.replace(path)  # never leave a half-written snapshot under its name
    info = {
        "time_s": day.sim.time_s,
        "trips": len(day.ledger),
        "bytes": path.stat().st_size,
        **(record or {}),
    }
    Path(str(path) + ".json").write_text(json.dumps(info, indent=1))


def load(
    path: Path,
    config: DayConfig | None = None,
    day_class: type[ScriptedDay] = ScriptedDay,
) -> ScriptedDay:
    """Resume a saved day, optionally with a new `DayConfig`.

    Args:
        path: a file written by `save`.
        day_class: the class of the resumed day: `ScriptedDay`, or a
            subclass that changes a decision (e.g. predictive dispatch). A
            subclass with state of its own adds it in `resumed()`.
        config: replaces the saved settings (for example a window's end,
            `window_config`); its `routing_workers` sets the new tables'
            workers. Settings that shaped the saved state (fleet size,
            depots, robotaxis on or off) must be the same.
    """
    with path.open("rb") as f:
        payload = pickle.load(f)  # our own files, under data/
    if payload["format"] != FORMAT:
        raise ValueError(f"{path}: snapshot format {payload['format']}, need {FORMAT}")

    sampler = DemandSampler.__new__(DemandSampler)
    sampler.__dict__.update(payload["sampler"])
    generator = torch.Generator()
    generator.set_state(payload["generator_state"])
    sampler._generator = generator  # pyright: ignore[reportPrivateUsage]

    day = day_class.__new__(day_class)
    day.__dict__.update(payload["day"])
    day.sampler = sampler
    if config is not None:
        _check_same_scenario(day.config, config)
        day.config = config
    day.routing = RoutingTables(day.net, day.config.routing_workers)
    refreshed_at = float(payload["refreshed_at_s"])
    if np.isfinite(refreshed_at):
        day.routing.refresh(
            day.refresh_estimate_s,
            refreshed_at,
            day._destinations_on_road(),  # pyright: ignore[reportPrivateUsage]
        )
    day.resumed()
    return day


def window_config(
    config: DayConfig, end_s: float, finish_s: float = 7_200.0
) -> DayConfig:
    """Settings for a window ending at `end_s`: requests stop there.

    The run then continues until every trip has finished (robotaxis need
    not be back in a depot), for at most `finish_s` more (design review
    item 4: trips requested in a window are never silently dropped).
    """
    return dataclasses.replace(
        config, day_s=end_s, finish_s=finish_s, wait_for_depots=False
    )


def window_summary(trips: pd.DataFrame, start_s: float, end_s: float) -> dict[str, Any]:
    """Counts for the trips requested in [start_s, end_s), unfinished ones named.

    A trip is unfinished if it has no arrival time at the end of the run
    (the finish cap or the wall-clock stop came first). Door-to-door times
    are over finished trips only, so the unfinished count must be read with
    them.
    """
    window = trips[(trips["request_s"] >= start_s) & (trips["request_s"] < end_s)]
    travelled = window[window["mode"] != int(TripMode.NO_TRAVEL)]
    finished = travelled[travelled["arrival_s"] >= 0]
    door_to_door = finished["arrival_s"] - finished["request_s"]
    robotaxi = finished["mode"] == int(TripMode.ROBOTAXI)
    return {
        "requests": len(window),
        "travelled": len(travelled),
        "unfinished": len(travelled) - len(finished),
        "by_robotaxi": int(robotaxi.sum()),
        "mean_door_to_door_s": float(door_to_door.mean()) if len(finished) else None,
        "median_door_to_door_s": (
            float(door_to_door.median()) if len(finished) else None
        ),
    }


def _check_same_scenario(saved: DayConfig, new: DayConfig) -> None:
    for name in ("fleet_size", "robotaxis", "seed", "depot_split_samples"):
        if getattr(saved, name) != getattr(new, name):
            raise ValueError(
                f"{name} differs from the snapshot's: "
                f"{getattr(new, name)} != {getattr(saved, name)}"
            )
