"""People per car on weekday car trips of Bay Area households, from the 2017 NHTS.

Run (standard library only), with the 2017 NHTS public CSV zip
(https://nhts.ornl.gov/assets/2016/download/csv.zip, sha256 4f1917d9...):

    python3 -I nhts_car_occupancy.py <csv.zip>

Same selection as nhts_bay_area_profile.py: HH_CBSA = 41860 (San
Francisco-Oakland-Hayward), TRAVDAY 03-05 (Tuesday-Thursday), weighted by
WTTRDFIN. Codes from the public-use codebook v1.2.

Private vehicles (TRPTRANS 03-06 car, SUV, van, pickup; 18 rental car):
every person trip is made by a driver or a passenger, so vehicle trips are
the person trips whose respondent drove (DRVR_FLG = 01), and people per car
is person trips / driver trips. The same ratio is also given by the mean of
1 / NUMONTRP (people on the trip, respondent included) as a check.

Taxi and ride-hail (TRPTRANS 17): the respondent never drives, so the ratio
is not defined; rides are estimated as the sum of weight / NUMONTRP, taking
NUMONTRP as the travelling party (whether it counts the driver is not stated
in the codebook).

Also printed for the subset with both trip ends in the densest tracts
(OTPPOPDN = DTPPOPDN = 30000, 25,000+ people per square mile), the density
closest to San Francisco's.
"""

import csv
import io
import sys
import zipfile

SF_OAKLAND_CBSA = "41860"
TUESDAY_TO_THURSDAY = {"03", "04", "05"}
PRIVATE = {"03", "04", "05", "06", "18"}
RIDE_HAIL = {"17"}
DENSEST_TRACT = "30000"


def main() -> None:
    sums: dict[str, list[float]] = {}  # name -> [person trips, driver trips, sum w/n, n]

    def add(name: str, weight: float, drove: bool, people: int) -> None:
        s = sums.setdefault(name, [0.0, 0.0, 0.0, 0.0])
        s[0] += weight
        s[1] += weight if drove else 0.0
        s[2] += weight / people if people > 0 else 0.0
        s[3] += 1

    with zipfile.ZipFile(sys.argv[1]) as archive, archive.open("trippub.csv") as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")):
            if row["HH_CBSA"] != SF_OAKLAND_CBSA or row["TRAVDAY"] not in TUESDAY_TO_THURSDAY:
                continue
            mode = row["TRPTRANS"]
            if mode not in PRIVATE and mode not in RIDE_HAIL:
                continue
            weight = float(row["WTTRDFIN"])
            people = int(row["NUMONTRP"])
            kind = "private" if mode in PRIVATE else "ride-hail"
            dense = row["OTPPOPDN"] == DENSEST_TRACT and row["DTPPOPDN"] == DENSEST_TRACT
            for name in (kind, f"{kind}, densest tracts") if dense else (kind,):
                add(name, weight, row["DRVR_FLG"] == "01", people)

    for name, (person, driver, by_people, n) in sorted(sums.items()):
        line = f"{name}: {int(n)} trips (unweighted), {person:,.0f} person trips (weighted)"
        if name.startswith("private"):
            line += (
                f"; people per car {person / driver:.3f} (driver flag),"
                f" {person / by_people:.3f} (1/NUMONTRP)"
            )
        else:
            line += f"; people per ride {person / by_people:.3f} (1/NUMONTRP)"
        print(line)


if __name__ == "__main__":
    main()
