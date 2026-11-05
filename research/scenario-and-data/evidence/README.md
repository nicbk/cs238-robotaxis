# Evidence for scenario and data

Scripts and pinned inputs behind the measurements in
[../demand-fit.md](../demand-fit.md). Inputs are downloaded, not committed.

## summarize_demand_sources.py

Standard library only:

    python3 -I summarize_demand_sources.py <download_dir>

| Input | URL | SHA-256 (downloaded 2026-11-04) |
|---|---|---|
| ConnectSF Trip Patterns (JSON, 450 rows) | https://api.sfcta.org/api/connectsf_trippattern | `90172536c2019e4ebc1fbea12017da602729b09ef000e6b7a215ee500392c5f3` |
| TNCs Today TAZ trip stats (CSV, 164,808 rows) | https://www.sfcta.org/sites/default/files/2019-06/trip_stats_taz_0.csv | `95121cdb18ab2f026e3506df7d427cc3fc33d908d92d433a8a436da3e654e344` |
| CMP 2025 mid-block daily totals (CSV) | https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_Fig4-27_Mid-Block_Mid-week_ADT.csv | `818236e63b6a6544ae01e626f54287e95898fd1888182a503c7521972b418ffa` |
| CMP 2025 mid-block peak totals (CSV) | https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_Fig4-28_Mid-Block_Mid-week_Average_AM-PM_Peak_Traffic_Counts.csv | `c9613e36f123fbb00c74c659d06ea400fa025f62c847c5ba01758338062402e9` |

The TNC file was downloaded twice (curl, then the script) with the same
checksum. The Trip Patterns API is live, so its checksum can change if
the SFCTA republishes it. sfcta.org returns 403 to Python's default
User-Agent, so the script sends a generic one.

## nhts_bay_area_profile.py

Weekday car-trip start times for Bay Area households (2017 NHTS):

    python3 -I nhts_bay_area_profile.py <dir_with_trippub.csv>

| Input | URL | SHA-256 (downloaded 2026-11-04) |
|---|---|---|
| 2017 NHTS public CSVs (zip, 84 MB) | https://nhts.ornl.gov/assets/2016/download/csv.zip | `4f1917d9470fbf351c325ee9fe7d4cdbf71715775d0e0c974ca57861b4d8704d` |

## nhts_car_occupancy.py

People per car on weekday car trips of Bay Area households (2017 NHTS),
for demand-fit.md decision 7; reads the zip directly:

    python3 -I nhts_car_occupancy.py <csv.zip>

Same input as above. Output on 2026-11-05: private cars 1.337 people per
car (driver flag; 1.412 by 1/NUMONTRP), 5,297 trips; densest tracts 1.155
(109 trips); ride-hail 1.276 people per ride (73 trips).

## Other files

The CMP report links many more CSVs (one per figure and attachment), for
example per-segment AM and PM speeds (`AttA1-1`, `AttA1-2`) and per-location
mid-block counts (`AttA3-1`), under
https://www.sfcta.org/sites/default/files/2025-12/.

Related, not yet used: the SF TAZ shapefile
(https://www.sfcta.org/sites/default/files/2019-06/TAZ981.zip) and the
district polygons (https://api.sfcta.org/api/csf_dist15).
