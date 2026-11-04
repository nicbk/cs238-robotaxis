"""Summarise the two public demand sources considered for fitting demand.

Run (standard library only):

    python3 -I summarize_demand_sources.py <download_dir>

It downloads into <download_dir> (if not already there) and prints:

1. SFCTA ConnectSF "Trip Patterns" (SF-CHAMP, base year 2015): daily person
   trips between 12 SF districts and 3 outside regions, by mode. Read from
   the public API behind https://connectsf-trippatterns.sfcta.org/
   (view `connectsf_trippattern`). Prints intra-SF totals by mode, and how
   far drawing each trip's destination independently of its origin is
   from the real district-to-district matrix (drive + Uber/Lyft).
3. SFCTA CMP 2025 mid-block counts (all vehicles, Tue-Thu, 29 locations):
   the share of the day's traffic in the AM peak (7-9 a.m.) and PM peak
   (4:30-6:30 p.m.), compared with the ride-hail profile's share in the
   same windows.
2. SFCTA "TNCs Today" (Nov-Dec 2016): ride-hail pickups and drop-offs per
   TAZ (981 zones), per day of week (0 = Monday) and hour (3..26, where
   24..26 are 0-2 a.m. of the next day). Prints totals per day and the
   Tuesday-Thursday hourly profile.

Units: trips per day, or per hour for the hourly profile.
"""

import collections
import csv
import hashlib
import json
import pathlib
import sys
import urllib.request

TRIP_PATTERN_URL = "https://api.sfcta.org/api/connectsf_trippattern"
TNC_TAZ_URL = "https://www.sfcta.org/sites/default/files/2019-06/trip_stats_taz_0.csv"
CMP_FILES = "https://www.sfcta.org/sites/default/files/2025-12/"
CMP_DAILY_URL = CMP_FILES + "SFCTA_CMP2025_Fig4-27_Mid-Block_Mid-week_ADT.csv"
CMP_PEAK_URL = CMP_FILES + "SFCTA_CMP2025_Fig4-28_Mid-Block_Mid-week_Average_AM-PM_Peak_Traffic_Counts.csv"
OUTSIDE_SF = {"south_bay", "east_bay", "north_bay"}
NON_DISTRICT_FIELDS = {"year", "group_mode", "group_purpose", "odistrict"}


def download(url: str, path: pathlib.Path) -> pathlib.Path:
    """Download once, then reuse the local copy. Prints its SHA-256."""
    if not path.exists():
        # sfcta.org answers 403 to Python's default User-Agent, so send a
        # generic client name.
        request = urllib.request.Request(url, headers={"User-Agent": "cs238-robotaxis-research"})
        with urllib.request.urlopen(request) as response:
            path.write_bytes(response.read())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"{path.name}: sha256 {digest}")
    return path


def district_key(name: str) -> str:
    """Map a row label ('Marina/N. Heights') to its column name ('marina_and_n_heights')."""
    return name.lower().replace(". ", "_").replace("/", "_and_").replace(" ", "_")


def summarize_trip_patterns(path: pathlib.Path) -> None:
    rows = json.loads(path.read_text())
    columns = [k for k in rows[0] if k not in NON_DISTRICT_FIELDS]
    sf_districts = [c for c in columns if c not in OUTSIDE_SF]
    print(f"\n[Trip Patterns] {len(rows)} rows, {len(sf_districts)} SF districts")

    for mode in ["total", "drive", "uber/lyft", "transit", "walk/bike"]:
        selected = [
            r for r in rows
            if r["year"] == "2015" and r["group_mode"] == mode and r["group_purpose"] == "total"
        ]
        intra_sf = sum(
            r[dest] for r in selected if district_key(r["odistrict"]) in sf_districts
            for dest in sf_districts
        )
        print(f"  2015 {mode:10s} intra-SF person trips/day: {intra_sf:,.0f}")

    # District-to-district matrix for car trips (drive + Uber/Lyft), intra-SF.
    car_rows = [
        r for r in rows
        if r["year"] == "2015" and r["group_mode"] in ("drive", "uber/lyft")
        and r["group_purpose"] == "total"
    ]
    matrix = collections.Counter()
    for r in car_rows:
        origin = district_key(r["odistrict"])
        if origin in sf_districts:
            for dest in sf_districts:
                matrix[(origin, dest)] += r[dest]
    total = sum(matrix.values())
    origin_totals = {o: sum(matrix[(o, d)] for d in sf_districts) for o in sf_districts}
    dest_totals = {d: sum(matrix[(o, d)] for o in sf_districts) for d in sf_districts}

    def independent(o: str, d: str) -> float:
        return origin_totals[o] * dest_totals[d] / total

    same_actual = sum(matrix[(o, o)] for o in sf_districts) / total
    same_indep = sum(independent(o, o) for o in sf_districts) / total
    tv_distance = 0.5 * sum(
        abs(matrix[(o, d)] - independent(o, d)) / total for o in sf_districts for d in sf_districts
    )
    print(f"  car trips (drive + Uber/Lyft) intra-SF/day: {total:,.0f}")
    print(f"  same-district share: actual {same_actual:.3f}, independent draws {same_indep:.3f}")
    print(f"  total-variation distance, actual vs independent OD: {tv_distance:.3f}")
    for o, d in [("richmond", "sunset"), ("richmond", "downtown"), ("sunset", "downtown")]:
        print(f"  {o} -> {d}: actual {matrix[(o, d)]:,.0f}, independent {independent(o, d):,.0f}")


def read_csv_rows(path: pathlib.Path) -> list[dict[str, str]]:
    """Read a CSV that may start with a UTF-8 byte-order mark."""
    return list(csv.DictReader(path.open(encoding="utf-8-sig")))


def tnc_weekday_profile(path: pathlib.Path) -> dict[int, float]:
    """Tue-Thu average ride-hail pickups per hour; keys 3..26 (24..26 = 0-2 a.m.)."""
    per_day_hour = collections.defaultdict(collections.Counter)
    for r in read_csv_rows(path):
        per_day_hour[r["day_of_week"]][int(r["hour"])] += float(r["pickups"])
    weekdays = ["1", "2", "3"]
    return {h: sum(per_day_hour[d][h] for d in weekdays) / len(weekdays) for h in range(3, 27)}


def summarize_cmp_peaks(daily_path: pathlib.Path, peak_path: pathlib.Path, tnc_path: pathlib.Path) -> None:
    daily = {r["Year"]: r for r in read_csv_rows(daily_path)}
    peaks = {r["Year"]: r for r in read_csv_rows(peak_path)}
    print("\n[CMP mid-block counts, all vehicles] share of daily traffic")
    for year in ["2015", "2019", "2023", "2025"]:
        day_total = float(daily[year]["all locations"])
        am = float(peaks[year]["All AM"]) / day_total
        pm = float(peaks[year]["All PM"]) / day_total
        print(f"  {year}: AM peak 7-9 {am:.1%}, PM peak 4:30-6:30 {pm:.1%}, daily {day_total:,.0f}")
    profile = tnc_weekday_profile(tnc_path)
    day_total = sum(profile.values())
    am_tnc = (profile[7] + profile[8]) / day_total
    pm_tnc = (0.5 * profile[16] + profile[17] + 0.5 * profile[18]) / day_total
    print(f"  ride-hail (2016, same windows): AM {am_tnc:.1%}, PM {pm_tnc:.1%}"
          " (half-hours split evenly within their hour)")


def summarize_tnc(path: pathlib.Path) -> None:
    rows = list(csv.DictReader(path.open()))
    per_day = collections.Counter()
    per_day_hour = collections.defaultdict(collections.Counter)
    for r in rows:
        pickups = float(r["pickups"])
        per_day[r["day_of_week"]] += pickups
        per_day_hour[r["day_of_week"]][int(r["hour"])] += pickups
    print(f"\n[TNCs Today] {len(rows)} rows, {len({r['taz'] for r in rows})} TAZs")
    for day in sorted(per_day):
        print(f"  day {day}: {per_day[day]:,.0f} pickups")
    weekdays = ["1", "2", "3"]  # Tuesday-Thursday, like the CMP counts
    profile = {h: sum(per_day_hour[d][h] for d in weekdays) / len(weekdays) for h in range(3, 27)}
    day_total = sum(profile.values())
    print(f"  Tue-Thu average: {day_total:,.0f} pickups/day")
    for hour in range(3, 27):
        print(f"  {hour % 24:02d}:00  {profile[hour]:7,.0f}  {100 * profile[hour] / day_total:4.1f}%")


def main() -> None:
    download_dir = pathlib.Path(sys.argv[1])
    download_dir.mkdir(parents=True, exist_ok=True)
    summarize_trip_patterns(download(TRIP_PATTERN_URL, download_dir / "connectsf_trippattern.json"))
    tnc_path = download(TNC_TAZ_URL, download_dir / "trip_stats_taz_0.csv")
    summarize_tnc(tnc_path)
    summarize_cmp_peaks(
        download(CMP_DAILY_URL, download_dir / "cmp2025_midblock_daily.csv"),
        download(CMP_PEAK_URL, download_dir / "cmp2025_midblock_peaks.csv"),
        tnc_path,
    )


if __name__ == "__main__":
    main()
