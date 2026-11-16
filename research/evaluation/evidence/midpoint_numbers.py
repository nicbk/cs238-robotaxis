"""Recompute the midpoint baseline figures from the stored full-day trip ledgers.

    uv run --group network-build python research/evaluation/evidence/midpoint_numbers.py

Inputs (git-ignored, from the results repository): the day-0 evaluation runs
H 2cb85846, S0 c1a6d73c, S1 c6727e68 under data/results/full_day/. Every
setup sees the same 1,303,128 requests (same demand seed), so trips are
compared row by row. Low memory: no all-pairs neighbour lists.
"""

import glob

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from cs238_robotaxis.experiments.full_day import SETUPS
from cs238_robotaxis.network.build import load_or_build
from cs238_robotaxis.network.road_network import SegmentKind

ROBOTAXI, CAR = 1, 2  # TripMode values


def load(key: str) -> pd.DataFrame:
    return pd.read_parquet(glob.glob(f"data/results/full_day/{key}*/trips.parquet")[0])


h, s0, s1 = load("2cb85846"), load("c1a6d73c"), load("c6727e68")
assert (h.request_s.values == s0.request_s.values).all()
assert (h.request_s.values == s1.request_s.values).all()


def d2d(s: pd.DataFrame) -> np.ndarray:
    return (s.arrival_s - s.request_s).values


hd = d2d(h)
ok_all = (h.arrival_s.values >= 0) & (s0.arrival_s.values >= 0) & (s1.arrival_s.values >= 0)

print("== Gap to H, decomposed (all finished trips of each pair)")
for name, s in (("S0", s0), ("S1", s1)):
    ok = (s.arrival_s.values >= 0) & (h.arrival_s.values >= 0)
    d = d2d(s)
    rt = ok & (s["mode"].values == ROBOTAXI)
    car = ok & (s["mode"].values == CAR)
    n = ok.sum()
    wait = (s.pickup_s - s.request_s).values
    ride = (s.arrival_s - s.pickup_s).values
    print(
        f"{name}: all {d[ok].mean():.1f} vs H {hd[ok].mean():.1f} (gap {(d - hd)[ok].mean():+.1f});"
        f" robotaxi trips {rt.sum()}: wait {wait[rt].mean():.1f} ride {ride[rt].mean():.1f}"
        f" same trips driven in H {hd[rt].mean():.1f}; robotaxi d2d faster than H for"
        f" {np.mean(d[rt] < hd[rt]):.1%}; ride faster than H drive for {np.mean(ride[rt] < hd[rt]):.1%}"
    )
    print(
        f"   contributions to the all-trip gap: wait {wait[rt].sum() / n:+.1f},"
        f" ride vs drive {(ride - hd)[rt].sum() / n:+.1f},"
        f" car trips {(d - hd)[car].sum() / n:+.1f}"
        f" (car trips {car.sum()}: {d[car].mean():.1f} vs H {hd[car].mean():.1f})"
    )

print("== S1 by clock hour of request")
s = s1.copy()
s["hour"] = ((3 + s.request_s // 3600) % 24).astype(int)
s["h_d2d"] = hd
s["d2d"] = d2d(s1)
rt = s["mode"] == ROBOTAXI
s["wait"] = np.where(rt, s.pickup_s - s.request_s, np.nan)
s["ride"] = np.where(rt, s.arrival_s - s.pickup_s, np.nan)
s["h_rt"] = np.where(rt, s.h_d2d, np.nan)
s["s0_minus"] = np.where(ok_all, d2d(s1) - d2d(s0), np.nan)
g = s.groupby("hour")
table = pd.DataFrame(
    {
        "requests": g.size(),
        "robotaxi_%": g["mode"].apply(lambda m: (m == ROBOTAXI).mean() * 100).round(0),
        "no_free_%": (g["no_robotaxi_free"].mean() * 100).round(0),
        "eta_over_10min_%": (g["denied"].mean() * 100).round(0),
        "wait_s": g["wait"].mean().round(0),
        "ride_s": g["ride"].mean().round(0),
        "same_trip_H_s": g["h_rt"].mean().round(0),
        "S1_all_s": g["d2d"].mean().round(0),
        "H_all_s": g["h_d2d"].mean().round(0),
        "S1_minus_S0_s": g["s0_minus"].mean().round(0),
    }
)
print(table.to_string())

print("== Tunnel: S1 against S0")
print(f"all-trip mean S1-S0: {(d2d(s1) - d2d(s0))[ok_all].mean():+.1f} s")
print(f"robotaxi trips: S0 {(s0['mode'] == ROBOTAXI).sum()} S1 {(s1['mode'] == ROBOTAXI).sum()}")
tun = ok_all & (s1.used_tunnel.values == 1) & (s1["mode"].values == ROBOTAXI)
ride1 = (s1.arrival_s - s1.pickup_s).values
wait1 = (s1.pickup_s - s1.request_s).values
print(
    f"tunnel trips {tun.sum()}: wait {wait1[tun].mean():.0f} ride {ride1[tun].mean():.0f}"
    f" vs same trip driven in H {hd[tun].mean():.0f}; ride faster for {np.mean(ride1[tun] < hd[tun]):.0%}"
)
both = tun & (s0["mode"].values == ROBOTAXI)
ride0 = (s0.arrival_s - s0.pickup_s).values
print(f"tunnel trips also by robotaxi in S0 ({both.sum()}): ride S0 {ride0[both].mean():.0f} S1 {ride1[both].mean():.0f}")

print("== Break-even parking-and-walk time added to car trips")
for name, s in (("S0", s0), ("S1", s1)):
    ok = (s.arrival_s.values >= 0) & (h.arrival_s.values >= 0)
    gap = (d2d(s) - hd)[ok].mean()
    car_share_s = np.mean(s["mode"].values[ok] == CAR)
    car_share_h = np.mean(h["mode"].values[ok] == CAR)
    p = gap / (car_share_h - car_share_s)
    print(f"{name}: gap {gap:.1f} s, car share {car_share_s:.3f} vs H {car_share_h:.3f}: break-even {p:.0f} s = {p / 60:.1f} min")

print("== Requests with a robotaxi drop-off within 500 m in the next 120 s (S1, 7-9 a.m.)")
net, _ = load_or_build(SETUPS["S1"][0])
xy = np.stack([net.junction_x_m, net.junction_y_m], 1)
t0, t1 = 4 * 3600, 6 * 3600
req = s1[(s1.request_s >= t0) & (s1.request_s < t1) & (s1["mode"] != 3)]
drops = s1[(s1["mode"] == ROBOTAXI) & (s1.arrival_s >= t0) & (s1.arrival_s < t1 + 120)]
hit = np.zeros(len(req), dtype=bool)
req_t = req.request_s.values
req_xy = xy[req.origin_junction.values]
for start in range(t0, t1, 120):
    r = np.flatnonzero((req_t >= start) & (req_t < start + 120))
    dsel = drops[(drops.arrival_s >= start) & (drops.arrival_s < start + 240)]
    if len(r) == 0 or len(dsel) == 0:
        continue
    tree = cKDTree(xy[dsel.destination_junction.values])
    dt = dsel.arrival_s.values
    for i, nb in zip(r, tree.query_ball_point(req_xy[r], 500.0)):
        if nb:
            ti = dt[nb]
            hit[i] = bool(np.any((ti >= req_t[i]) & (ti < req_t[i] + 120)))
served = (req["mode"] == ROBOTAXI).values
print(f"all {hit.mean():.1%} (n={len(req)}), served {hit[served].mean():.1%}, not served {hit[~served].mean():.1%}")

print("== Network")
kind = net.segment_kind
for k in SegmentKind:
    m = kind == int(k)
    print(f"{k.name}: {m.sum()} segments, {net.segment_length_m[m].sum() / 1000:.1f} km")
print(f"junctions {len(net.junction_x_m)}, signals {len(net.signal_lon)}, portals {list(net.portal_name)}, depots {list(net.depot_name)}")
