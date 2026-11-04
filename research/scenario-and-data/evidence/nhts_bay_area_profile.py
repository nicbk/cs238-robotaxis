"""Weekday car-trip start times for Bay Area households, from the 2017 NHTS.

Run (standard library only), with the unzipped 2017 NHTS public CSVs
(https://nhts.ornl.gov/assets/2016/download/csv.zip, 84 MB zipped, 830 MB
unzipped):

    python3 -I nhts_bay_area_profile.py <dir_with_trippub.csv>

Selection, using codes from the 2017 NHTS public-use codebook v1.2
(https://nhts.ornl.gov/assets/codebook_v1.2.pdf):
- HH_CBSA = 41860 (San Francisco-Oakland-Hayward metro area);
- TRAVDAY in 03-05 (Tuesday-Thursday, as in the CMP counts);
- TRPTRANS in 03-06, 17, 18 (car, SUV, van, pickup, taxi/Uber/Lyft, rental).
Trips are weighted by WTTRDFIN and binned by start time STRTTIME (HHMM).

Prints the share of trips starting in each clock hour, and in the CMP's
AM peak (7-9 a.m.) and PM peak (4:30-6:30 p.m.), for all selected trips
and for trips whose origin and destination tracts both have 25,000 or more
people per square mile (OTPPOPDN = DTPPOPDN = 30000), the density closest
to San Francisco's.
"""

import collections
import csv
import pathlib
import sys

SF_OAKLAND_CBSA = "41860"
TUESDAY_TO_THURSDAY = {"03", "04", "05"}
CAR_MODES = {"03", "04", "05", "06", "17", "18"}
DENSEST_TRACT = "30000"  # 25,000-999,999 persons per square mile


def print_profile(name: str, start_hours: collections.Counter, unweighted: int) -> None:
    """start_hours: weight per start time in fractional hours (0.0 <= h < 24)."""
    total = sum(start_hours.values())
    am = sum(w for h, w in start_hours.items() if 7.0 <= h < 9.0) / total
    pm = sum(w for h, w in start_hours.items() if 16.5 <= h < 18.5) / total
    print(f"\n{name}: {unweighted} trips (unweighted)")
    print(f"  AM peak 7-9: {am:.1%}   PM peak 4:30-6:30: {pm:.1%}")
    for hour in range(24):
        share = sum(w for h, w in start_hours.items() if hour <= h < hour + 1) / total
        print(f"  {hour:02d}:00  {share:5.1%}")


def main() -> None:
    trip_file = pathlib.Path(sys.argv[1]) / "trippub.csv"
    all_trips, dense_trips = collections.Counter(), collections.Counter()
    n_all = n_dense = 0
    households = set()
    with trip_file.open(newline="") as f:
        for r in csv.DictReader(f):
            if (r["HH_CBSA"] != SF_OAKLAND_CBSA or r["TRAVDAY"] not in TUESDAY_TO_THURSDAY
                    or r["TRPTRANS"] not in CAR_MODES):
                continue
            hhmm = int(r["STRTTIME"])
            start = hhmm // 100 + (hhmm % 100) / 60
            weight = float(r["WTTRDFIN"])
            all_trips[start] += weight
            n_all += 1
            households.add(r["HOUSEID"])
            if r["OTPPOPDN"] == DENSEST_TRACT and r["DTPPOPDN"] == DENSEST_TRACT:
                dense_trips[start] += weight
                n_dense += 1
    print(f"{len(households)} households")
    print_profile("Bay Area car trips", all_trips, n_all)
    print_profile("Densest tracts only (origin and destination)", dense_trips, n_dense)


if __name__ == "__main__":
    main()
