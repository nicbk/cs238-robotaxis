"""Simulated against measured arterial speed, hour by hour, and where delay is.

    uv run --group network-build python -u research/simulation/evidence/speed_by_hour.py H 10

Simulates setup H on evaluation day 0 from 3:00 a.m. up to the given clock
hour. For every clock hour it records, per network segment, the number of
vehicles that left the segment and their total time on it (entering to
leaving, so including the wait at its end), as experiments/full_day.py does
for the CMP windows. It then reports, per hour:

- the simulated mean speed on the CMP segments matched with coverage 0.8-1.2
  (evaluation/cmp_speeds.py), against the measured INRIX speed for the same
  segments and hour, Tuesday-Thursday averages for April-May 2025 from the
  SFCTA congestion dashboard API (inrix_rt_hourly_exp; downloaded once to
  data/diagnostics/speed_by_hour/);
- where the time on those segments goes: free travel at the speed limit,
  and the remaining delay split by the control at the segment's end
  (signal, all-way stop, two-way stop for the stopped approach, none).

Outputs in data/diagnostics/speed_by_hour/<setup>_<hour>/. Not project code
(README.md in this folder).
"""

from __future__ import annotations

# pyright: basic
import json
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

from cs238_robotaxis.demand.build import load_or_fit
from cs238_robotaxis.demand.seeds import day_seed
from cs238_robotaxis.evaluation import cmp_speeds
from cs238_robotaxis.evaluation import sources as eval_sources
from cs238_robotaxis.experiments import process
from cs238_robotaxis.experiments.full_day import SETUPS
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.network.road_network import JunctionControl
from cs238_robotaxis.network.sources import fetch
from cs238_robotaxis.policies.scripted_day import DayConfig, ScriptedDay
from cs238_robotaxis.records.cache_key import REPO_ROOT

INRIX_URL = (
    "https://api.sfcta.org/api/inrix_rt_hourly_exp"
    "?select=cmp_segid,date,period,avg_speed&date=eq.{month}"
)
MONTHS = ("2025-04", "2025-05")
MPH_PER_MPS = 3600.0 / 1609.344


def measured_by_hour(cache_dir) -> pd.DataFrame:
    """Measured mean speed (mph) per CMP segment (rows) and clock hour (columns)."""
    path = cache_dir / "inrix_hourly_2025_apr_may.json"
    if not path.exists():
        rows: list[dict[str, object]] = []
        for month in MONTHS:
            url = INRIX_URL.format(month=month)
            with urllib.request.urlopen(url, timeout=300) as response:
                part = json.loads(response.read())
            if not part:
                raise RuntimeError(f"no measured speeds returned for {month}")
            rows.extend(part)
        path.write_text(json.dumps(rows))
    rows = pd.DataFrame(json.loads(path.read_text()))
    rows["hour"] = rows["period"].astype(str).str.strip().astype(int)
    return rows.pivot_table(index="cmp_segid", columns="hour", values="avg_speed")


def main() -> None:
    """Command line: setup and last clock hour."""
    setup, until_clock_h = sys.argv[1], int(sys.argv[2])
    process.configure(2)
    network_config, robotaxis = SETUPS[setup]
    network, _ = load_or_build(network_config)
    demand, _ = load_or_fit()
    out = REPO_ROOT / "data" / "diagnostics" / "speed_by_hour" / f"{setup}_{until_clock_h}"
    out.mkdir(parents=True, exist_ok=True)
    measured = measured_by_hour(out.parent)

    end_s = (until_clock_h - 3) * 3600.0
    config = DayConfig(robotaxis=robotaxis, day_s=end_s, finish_s=0.0)
    day = ScriptedDay(network, demand, day_seed(0, "eval", 0), config=config)
    hours = range(3, until_clock_h)
    S = network.num_segments
    time_sum = {h: np.zeros(S) for h in hours}
    count = {h: np.zeros(S, dtype=np.int64) for h in hours}
    began = time.time()
    try:
        while day.sim.time_s < end_s:
            day.step()
            t = day.sim.time_s - day.sim.config.step_s
            h = int(t // 3600) + 3
            seg = day.sim.last_departed_segment.numpy()
            np.add.at(time_sum[h], seg, day.sim.last_departed_duration_s.numpy())
            np.add.at(count[h], seg, 1)
            if round(day.sim.time_s) % 3600 == 0:
                print(f"{h + 1:02d}:00 wall {time.time() - began:5.0f} s", flush=True)
    finally:
        day.routing.close()

    match = cmp_speeds.match_cmp_segments(network, fetch(eval_sources.CMP_SEGMENTS))
    coverage = np.array(
        [
            float(network.segment_length_m[m].sum()) / length if len(m) else 0.0
            for m, length in zip(match.members, match.length_m, strict=True)
        ]
    )
    good = (coverage >= 0.8) & (coverage <= 1.2)
    free_s = network.segment_length_m / network.segment_speed_limit_mps
    control = network.junction_control[network.segment_to]
    stopped = network.segment_stop
    kinds = {
        "signal": control == int(JunctionControl.SIGNAL),
        "all_way": (control == int(JunctionControl.ALL_WAY_STOP)) & stopped,
        "two_way_minor": (control == int(JunctionControl.TWO_WAY_STOP)) & stopped,
        "none": ~(
            (control == int(JunctionControl.SIGNAL))
            | ((control != int(JunctionControl.UNCONTROLLED)) & stopped)
        ),
    }
    members = np.unique(np.concatenate([m for m, g in zip(match.members, good) if g]))
    rows = []
    for h in hours:
        sim = cmp_speeds.simulated_cmp_speeds_mph(match, network, time_sum[h], count[h])
        ids = np.array(match.cmp_id)
        both = good & ~np.isnan(sim)
        meas = np.array(
            [measured.at[i, h] if i in measured.index else np.nan for i in ids]
        )
        both &= ~np.isnan(meas)
        n = count[h][members]
        total = time_sum[h][members].sum()
        free = (free_s[members] * n).sum()
        row = {
            "clock_hour": h,
            "segments": int(both.sum()),
            "simulated_mph": float(np.mean(sim[both])) if both.any() else np.nan,
            "measured_mph": float(np.mean(meas[both])) if both.any() else np.nan,
            "median_ratio": float(np.median(sim[both] / meas[both])) if both.any() else np.nan,
            "free_share": float(free / total) if total else np.nan,
        }
        delay = time_sum[h] - free_s * count[h]
        for name, mask in kinds.items():
            sel = members[mask[members]]
            row[f"delay_share_{name}"] = float(delay[sel].sum() / total) if total else np.nan
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(out / "by_hour.csv", index=False)
    print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
