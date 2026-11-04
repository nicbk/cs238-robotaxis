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

The TNC file was downloaded twice (curl, then the script) with the same
checksum. The Trip Patterns API is live, so its checksum can change if
the SFCTA republishes it. sfcta.org returns 403 to Python's default
User-Agent, so the script sends a generic one.

Related, not yet used: the SF TAZ shapefile
(https://www.sfcta.org/sites/default/files/2019-06/TAZ981.zip) and the
district polygons (https://api.sfcta.org/api/csf_dist15).
