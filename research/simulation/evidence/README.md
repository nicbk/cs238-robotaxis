# Evidence scripts

These are throwaway exploration scripts that produced the measurements in
[../road-network.md](../road-network.md) and
[../simulator-engine.md](../simulator-engine.md). They are not project code.
They are kept so that the numbers can be reproduced.

Environment (2026-11-03): this repository's cloud session, with 4 CPUs,
15 GB RAM, Python 3.13, and a virtual environment containing `osmnx==2.1.1`,
`uxsim==1.15.1`, `networkx 3.7`, `numpy 2.5.4`, and `scipy`.

| Script | Produces |
|---|---|
| `build_sf_graph.py OSM_GZ OUT_DIR` | The simplified SF drive graph (GraphML) and `sf_drive_stats.json` |
| `compare_signals.py GRAPHML SIGNALS_JSON` | OSM signal coverage against the SFMTA signal inventory |
| `bench_uxsim.py GRAPHML DELTAN CPP SIM_S VEH_PER_H SEED [DUO_UPDATE_S]` | UXsim run time on the SF graph |
| `bench_mlp.py` | Batched small-MLP evaluations per second on CPU |
| `check_oneway_and_exits.py GRAPHML` | One-way handling, and the number of sensible exits per junction arrival |
| `oneway_examples.py GRAPHML` | One-way segments that also have a reverse segment on the same OSM way |
| `gridlock_probe.py SETUP CLOCK_HOUR` | Why queued vehicles wait, rings of full streets, and hops per vehicle, every 5 simulated minutes (run with `uv run --group network-build python -u`; project environment, 2026-11-05). Findings in [../queue-simulator.md](../queue-simulator.md) |
| `speed_by_hour.py SETUP CLOCK_HOUR` | Simulated against measured (INRIX, SFCTA API) CMP arterial speeds for every clock hour, and the delay split by junction control (project environment, 2026-11-05). Findings in [../queue-simulator.md](../queue-simulator.md) |
| `bench_day.py SETUP HOURS OUT_DIR [--profile]` | Wall clock, routing time and (optionally) a cProfile of a scripted day from 3:00 a.m., plus its full trip ledger and final vehicle arrays, so a speed-up can be checked to change nothing (project environment, 2026-11-16) |

Inputs:

- `SanFrancisco.osm.gz` from
  <https://download.bbbike.org/osm/bbbike/SanFrancisco/SanFrancisco.osm.gz>
  (Last-Modified 2026-11-01, newest OSM object 2026-10-30,
  md5 `758f95471996d3a67f8f5d7c9751f8ed`, matching BBBike's `CHECKSUM.txt`).
- The SFMTA signal inventory, `https://data.sfgov.org/resource/ybh5-27n2.json?$limit=5000`
  (1,507 rows on 2026-11-03).
