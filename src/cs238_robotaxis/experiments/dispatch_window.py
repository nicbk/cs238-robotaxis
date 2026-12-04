r"""One 7-8 a.m. window of experiment A (predictive dispatch), or its baseline.

    uv run python -m cs238_robotaxis.experiments.dispatch_window S1 \\
        --namespace eval --policy scripted

Starts from the saved 7:00 a.m. state (data/snapshots/, made by
make_snapshot.py), samples requests until 8:00 a.m., then runs until every
trip has finished (snapshot.window_config). Writes, under
`data/results/dispatch_a/<setup>_<namespace><day>_<policy>/`:

- `trips.parquet`: the trip ledger of the whole run;
- `summary.json`: counts and times for trips requested in the window, the
  record of what produced them (code version, snapshot, configs, belief),
  and the wall clock.

An existing result with the same record is reused, not recomputed.

Policies (experiment A, research/learning-methods/dispatch-experiment-a.md):
- `scripted`: the scripted dispatcher (S0/S1 behaviour);
- `plugin`, `mean`, `risk`: predictive dispatch, choosing by the raw
  estimate, by the expected pickup time under the learned belief, or by its
  80th percentile. These need `--belief` (a training window's trips).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.full_day import THREADS
from cs238_robotaxis.experiments.make_snapshot import clock_s, snapshot_path
from cs238_robotaxis.policies import snapshot
from cs238_robotaxis.policies.scripted_day import ScriptedDay
from cs238_robotaxis.policies.trips import TripMode
from cs238_robotaxis.records.cache_key import REPO_ROOT, code_version

RESULTS = REPO_ROOT / "data" / "results" / "dispatch_a"
START_HOUR, END_HOUR = 7.0, 8.0
WALL_LIMIT_S = 3600.0  # hard stop for one window
ROUTING_WORKERS = 2  # two windows run side by side on 4 CPUs
PARKING_MIN = (0, 3, 5, 8)  # parking-and-walk times added to car trips
# Beliefs fitted on training day 0's scripted 7-8 a.m. window (2026-11-16,
# research/learning-methods/dispatch-experiment-a.md): coefficients, noise
# and number of legs. The trip files they came from were lost on 2026-12-04.
RECORDED_BELIEFS: dict[str, tuple[tuple[float, float, float], float, int]] = {
    "S0": ((0.2168, 0.9506, -0.0006), 0.2447, 20_519),
    "S1": ((0.3191, 0.9326, 0.0066), 0.2435, 21_365),
}


def result_dir(setup: str, namespace: str, day: int, policy: str) -> Path:
    """Where one window's result lives."""
    return RESULTS / f"{setup}_{namespace}{day}_{policy}"


def window_stats(trips: pd.DataFrame, start_s: float, end_s: float) -> dict[str, Any]:
    """Counts and times for the trips requested in [start_s, end_s)."""
    stats = snapshot.window_summary(trips, start_s, end_s)
    window = trips[(trips["request_s"] >= start_s) & (trips["request_s"] < end_s)]
    window = window[window["mode"] != int(TripMode.NO_TRAVEL)]
    done = window[window["arrival_s"] >= 0]
    taxi = done[done["mode"] == int(TripMode.ROBOTAXI)]
    car = done[done["mode"] == int(TripMode.CAR)]
    d2d = done["arrival_s"] - done["request_s"]
    is_car = (done["mode"] == int(TripMode.CAR)).to_numpy()
    stats.update(
        {
            "robotaxi_wait_mean_s": float((taxi["pickup_s"] - taxi["request_s"]).mean())
            if len(taxi)
            else None,
            "robotaxi_ride_mean_s": float((taxi["arrival_s"] - taxi["pickup_s"]).mean())
            if len(taxi)
            else None,
            "robotaxi_door_to_door_mean_s": float(
                (taxi["arrival_s"] - taxi["request_s"]).mean()
            )
            if len(taxi)
            else None,
            "car_door_to_door_mean_s": float(
                (car["arrival_s"] - car["request_s"]).mean()
            )
            if len(car)
            else None,
            "denied_eta_over_patience": int(window["denied"].sum()),
            "no_robotaxi_free": int(window["no_robotaxi_free"].sum()),
            "cancelled": int(window["cancelled"].sum()),
            "tunnel_trips": int(taxi["used_tunnel"].sum()),
            "mean_door_to_door_with_parking_s": {
                str(p): float((d2d.to_numpy() + 60.0 * p * is_car).mean())
                for p in PARKING_MIN
            },
        }
    )
    return stats


def main() -> None:
    """Command line: see the module docstring."""
    parser = argparse.ArgumentParser(description="Run one 7-8 a.m. window.")
    parser.add_argument("setup", choices=("H", "S0", "S1", "L"))
    parser.add_argument("--namespace", default="eval", choices=("eval", "train"))
    parser.add_argument("--day", type=int, default=0)
    parser.add_argument(
        "--policy",
        default="scripted",
        choices=("scripted", "plugin", "mean", "risk", "routed", "aligned"),
    )
    parser.add_argument("--belief", type=Path, default=None, help="training trips")
    parser.add_argument(
        "--belief-recorded",
        choices=sorted(RECORDED_BELIEFS),
        default=None,
        help="use a belief recorded in dispatch-experiment-a.md instead of --belief",
    )
    parser.add_argument(
        "--parking-min",
        type=float,
        default=0.0,
        help='parking-and-walk time of a car trip, used by "aligned"',
    )
    args = parser.parse_args()

    source = snapshot_path(args.setup, args.namespace, args.day, START_HOUR)
    name = args.policy
    if args.policy == "aligned":
        name = f"aligned_p{args.parking_min:g}"
    out = result_dir(args.setup, args.namespace, args.day, name)
    record: dict[str, Any] = {
        "setup": args.setup,
        "namespace": args.namespace,
        "day": args.day,
        "policy": args.policy,
        "window_clock_hours": [START_HOUR, END_HOUR],
        "snapshot": str(source.relative_to(REPO_ROOT)),
        "snapshot_record": json.loads(Path(str(source) + ".json").read_text()),
        "belief_trips": str(args.belief) if args.belief else None,
        "belief_recorded": args.belief_recorded,
        "parking_min": args.parking_min if args.policy == "aligned" else None,
        "code": code_version(),
        "routing_workers": ROUTING_WORKERS,
    }
    summary_path = out / "summary.json"
    if summary_path.exists():
        saved = json.loads(summary_path.read_text())
        if saved.get("record") == record:
            print(f"reusing {out}")
            return

    process.configure(THREADS)
    start_s, end_s = clock_s(START_HOUR), clock_s(END_HOUR)
    if args.policy == "scripted":
        day_class: type[ScriptedDay] = ScriptedDay
    else:
        from cs238_robotaxis.policies import predictive_dispatch

        day_class = predictive_dispatch.PredictiveDay
    saved_config: dict[str, Any] = json.loads(Path(str(source) + ".json").read_text())[
        "day_config"
    ]
    from cs238_robotaxis.policies.scripted_day import DayConfig

    fields: dict[str, Any] = {**saved_config, "routing_workers": ROUTING_WORKERS}
    config = snapshot.window_config(DayConfig(**fields), end_s)
    day = snapshot.load(source, config, day_class)
    if args.policy != "scripted":
        from cs238_robotaxis.policies import predictive_dispatch

        assert isinstance(day, predictive_dispatch.PredictiveDay)
        if args.belief_recorded is not None:
            beta, sigma, legs = RECORDED_BELIEFS[args.belief_recorded]
            belief = predictive_dispatch.TravelTimeBelief.from_recorded(
                beta, sigma, legs
            )
        elif args.belief is not None:
            belief = predictive_dispatch.TravelTimeBelief.fit_from_trips(
                pd.read_parquet(args.belief), start_s, end_s
            )
        else:
            raise SystemExit("--belief or --belief-recorded is needed")
        day.configure(
            args.policy, belief, seed=args.day, parking_s=60.0 * args.parking_min
        )
        record["belief"] = belief.describe()
    began = time.time()
    result = day.run(progress=True, wall_limit_s=WALL_LIMIT_S)
    out.mkdir(parents=True, exist_ok=True)
    result.trips.to_parquet(out / "trips.parquet")
    summary: dict[str, Any] = {
        "record": record,
        "status": result.status,
        "wall_clock_s": round(time.time() - began, 1),
        "end_clock_hour": round(3 + result.end_time_s / 3600, 3),
        "window": window_stats(result.trips, start_s, end_s),
    }
    if args.policy != "scripted":
        from cs238_robotaxis.policies import predictive_dispatch

        assert isinstance(day, predictive_dispatch.PredictiveDay)
        summary["dispatch"] = day.dispatch_counts()
    summary_path.write_text(json.dumps(summary, indent=1, default=_json_default))
    print(json.dumps(summary["window"], indent=1, default=_json_default), flush=True)


def _json_default(value: Any) -> Any:
    if isinstance(value, np.generic):
        return cast(Any, value).item()
    raise TypeError(f"not JSON serialisable: {value!r}")


if __name__ == "__main__":
    main()
