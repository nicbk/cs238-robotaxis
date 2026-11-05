"""Fit the demand model once, cache it, and report how well it fits.

Run:

    uv run --group network-build python -m cs238_robotaxis.demand.build

Stored in `data/demand/<cache key>/` with `record.json` written last.
Decided design: research/scenario-and-data/demand-fit.md. Fitting choices
that nobody decided are in `DemandFitConfig`.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import platform
import sys
import time
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np

from cs238_robotaxis.demand import sources
from cs238_robotaxis.demand.model import DemandModel
from cs238_robotaxis.demand.periods import PERIOD_HOURS, PERIOD_NAMES
from cs238_robotaxis.network.sources import fetch
from cs238_robotaxis.records.cache_key import (
    REPO_ROOT,
    cache_key,
    code_version,
    file_sha256,
)
from cs238_robotaxis.records.write_once import publish, scratch_dir

DEMAND_DIR = REPO_ROOT / "data" / "demand"


@dataclass(frozen=True)
class DemandFitConfig:
    """Fitting choices (agent's, awaiting review) and decided totals."""

    # Intra-SF person trips by car per typical weekday, ConnectSF Trip
    # Patterns 2015 (author, 2026-11-04: drive plus Uber/Lyft, 1.73M).
    drive_person_trips_per_day: float = 1_495_485.0
    ride_hail_person_trips_per_day: float = 235_325.0
    # People per vehicle trip, to turn person trips into vehicle trips: one
    # request is one party, which travels in one car (author, 2026-11-05: "we
    # mapped vehicles 1:1 to people ... too many cars"). Measured in the 2017
    # NHTS, Bay Area households, Tuesday-Thursday (research/scenario-and-data/
    # evidence/nhts_car_occupancy.py): private cars 1.337 (person trips per
    # driver trip, 5,297 trips); taxi and ride-hail 1.276 (mean party size,
    # only 73 trips). Agent's choice of measure, awaiting review.
    people_per_car: float = 1.337
    people_per_ride_hail: float = 1.276
    # Candidate numbers of mixture components; the one with the best held-out
    # log-likelihood on the AM-peak origins is used for every mixture. Measured
    # 2026-11-04: the score keeps rising past 64 but by less each doubling
    # (+0.033 nats per point at 128, +0.019 at 256), so 64 is the largest
    # candidate. Open question in research/scenario-and-data/demand-fit.md.
    component_candidates: tuple[int, ...] = (8, 16, 32, 64)
    points_per_fit: int = 150_000
    held_out_share: float = 0.2
    raster_cell_m: float = 25.0
    seed: int = 0


DEFAULT = DemandFitConfig()
"""The demand model every decided experiment uses."""


def trips_per_day(config: DemandFitConfig) -> float:
    """Vehicle trips (requests) per weekday: person trips over people per car.

    About 1.303M with the defaults (1.119M by private car and 0.184M by
    ride-hail), against 1.731M person trips.
    """
    return (
        config.drive_person_trips_per_day / config.people_per_car
        + config.ride_hail_person_trips_per_day / config.people_per_ride_hail
    )


def demand_key(config: DemandFitConfig) -> str:
    """Cache key of the model fitted with `config` from the pinned inputs."""
    return cache_key(
        "demand",
        dataclasses.asdict(config),
        {p.name: p.sha256 for p in sources.ALL_INPUTS},
    )


def load_or_fit(config: DemandFitConfig = DEFAULT) -> tuple[DemandModel, Path]:
    """The demand model for `config`, from the cache if present."""
    key = demand_key(config)
    directory = DEMAND_DIR / key
    if (directory / "record.json").exists():
        return DemandModel.load(directory), directory
    return _fit(config, key, directory), directory


def tnc_period_weights(
    tnc_csv: Path, taz_ids: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Tue-Thu average pickups and drop-offs per (period, TAZ).

    TNC hours are clock hours 3..26 (24-26 = 0-2 a.m.). A period boundary on
    a half hour (15:30, 18:30) splits that hour's counts evenly.
    """
    index = {int(t): i for i, t in enumerate(taz_ids)}
    pickups = np.zeros((24, len(taz_ids)))
    dropoffs = np.zeros((24, len(taz_ids)))
    with tnc_csv.open() as f:
        for row in csv.DictReader(f):
            if row["day_of_week"] not in ("1", "2", "3"):
                continue
            h = int(row["hour"]) - 3
            z = index[int(row["taz"])]
            pickups[h, z] += float(row["pickups"]) / 3.0
            dropoffs[h, z] += float(row["dropoffs"]) / 3.0
    overlap = np.zeros((len(PERIOD_HOURS), 24))
    for p, (start, end) in enumerate(PERIOD_HOURS):
        for h in range(24):
            lo, hi = max(start, 3 + h), min(end, 4 + h)
            overlap[p, h] = max(0.0, hi - lo)
    return overlap @ pickups, overlap @ dropoffs


def _fit(config: DemandFitConfig, key: str, directory: Path) -> DemandModel:
    from cs238_robotaxis.demand import mixtures, od_matrix, time_profile, zones

    started = time.time()
    rng = np.random.default_rng(config.seed)
    paths = {p.name: fetch(p) for p in sources.ALL_INPUTS}
    report: dict[str, Any] = {}

    districts = zones.load_districts(paths[sources.DISTRICTS.name])
    zone_set = zones.load_zones(paths[sources.TAZ_SHAPES.name], districts)
    raster = zones.rasterize(districts, config.raster_cell_m)
    n_districts = len(districts)
    report["zones"] = {
        "taz": len(zone_set.taz_id),
        "outside_districts": int(np.sum(zone_set.district < 0)),
    }

    matrix = od_matrix.car_trip_matrix(paths[sources.TRIP_PATTERNS.name])
    report["daily_car_trips_intra_sf"] = float(matrix.sum())
    pickups, dropoffs = tnc_period_weights(paths[sources.TNC_TAZ.name], zone_set.taz_id)

    # Reweight TNC zones so each district's daily total matches the SF model.
    daily_pick = mixtures.district_of_zone_weights(
        pickups.sum(0), zone_set.district, n_districts
    )
    daily_drop = mixtures.district_of_zone_weights(
        dropoffs.sum(0), zone_set.district, n_districts
    )
    origin_factor = matrix.sum(1) / daily_pick
    dest_factor = matrix.sum(0) / daily_drop
    valid = zone_set.district >= 0
    zone_origin = np.where(valid, pickups * origin_factor[zone_set.district], 0.0)
    zone_dest = np.where(valid, dropoffs * dest_factor[zone_set.district], 0.0)

    # Number of components, chosen once on the AM peak's origins.
    am = PERIOD_NAMES.index("am_peak")
    sample = mixtures.points_in_zones(
        zone_set.polygons, zone_origin[am], config.points_per_fit, rng
    )
    rng.shuffle(sample)
    split = int(len(sample) * (1 - config.held_out_share))
    scores = {
        k: mixtures.held_out_log_likelihood(
            sample[:split], sample[split:], k, config.seed
        )
        for k in config.component_candidates
    }
    components = max(scores, key=lambda k: scores[k])
    report["component_selection"] = {
        "held_out_log_likelihood": scores,
        "chosen": components,
    }

    origin_mix: list[mixtures.Mixture] = []
    dest_mix: list[mixtures.Mixture] = []
    dest_weights: list[np.ndarray] = []
    report["periods"] = {}
    for p, name in enumerate(PERIOD_NAMES):
        rows = mixtures.district_of_zone_weights(
            zone_origin[p], zone_set.district, n_districts
        )
        cols = mixtures.district_of_zone_weights(
            zone_dest[p], zone_set.district, n_districts
        )
        target = od_matrix.iterative_proportional_fit(
            matrix, rows / rows.sum(), cols / cols.sum()
        )
        conditional = target / target.sum(1, keepdims=True)

        o_points = mixtures.points_in_zones(
            zone_set.polygons, zone_origin[p], config.points_per_fit, rng
        )
        d_points = mixtures.points_in_zones(
            zone_set.polygons, zone_dest[p], config.points_per_fit, rng
        )
        o_mix = mixtures.fit_mixture(o_points, components, config.seed)
        d_mix = mixtures.fit_mixture(d_points, components, config.seed)
        mass = mixtures.component_district_mass(d_mix, raster, n_districts, rng)
        weights = mixtures.weights_for_target_rows(mass, d_mix.weights, conditional)
        achieved = weights @ mass
        origin_mass = mixtures.component_district_mass(o_mix, raster, n_districts, rng)
        origin_achieved = o_mix.weights @ origin_mass
        origin_target = rows / rows.sum()
        report["periods"][name] = {
            "od_total_variation_per_origin_mean": float(
                0.5 * np.abs(achieved - conditional).sum(1).mean()
            ),
            "origin_district_total_variation": float(
                0.5 * np.abs(origin_achieved - origin_target).sum()
            ),
            "same_district_share_target": float(np.trace(target) / target.sum()),
            "target_od_shares": (target / target.sum()).round(8).tolist(),
        }
        origin_mix.append(o_mix)
        dest_mix.append(d_mix)
        dest_weights.append(weights)

    am_share, pm_share = time_profile.cmp_peak_shares(
        paths[sources.CMP_DAILY.name], paths[sources.CMP_PEAKS.name]
    )
    shape = time_profile.corrected_shape(
        time_profile.count_half_hour_shape(), am_share, pm_share
    )
    rate_times, rate = time_profile.rate_knots(shape, trips_per_day(config))
    report["time_profile"] = {
        "cmp_am_share": am_share,
        "cmp_pm_share": pm_share,
        "half_hour_shares_from_midnight": shape.round(5).tolist(),
    }

    model = DemandModel(
        origin_weights=np.stack([m.weights for m in origin_mix]),
        origin_means=np.stack([m.means for m in origin_mix]),
        origin_covariances=np.stack([m.covariances for m in origin_mix]),
        destination_means=np.stack([m.means for m in dest_mix]),
        destination_covariances=np.stack([m.covariances for m in dest_mix]),
        destination_weights=np.stack(dest_weights),
        rate_times_s=rate_times,
        rate_per_s=rate,
        raster_grid=raster.grid,
        raster_origin_m=np.array([raster.x0_m, raster.y0_m]),
        raster_cell_m=raster.cell_m,
        trips_per_day=trips_per_day(config),
        district_names=zones.DISTRICTS,
        period_names=PERIOD_NAMES,
    )
    tmp = scratch_dir(directory)
    model.save(tmp)
    (tmp / "report.json").write_text(json.dumps(report, indent=1, default=str))
    record = {
        "stage": "demand",
        "key": key,
        "config": dataclasses.asdict(config),
        "code": code_version(),
        "uv_lock_sha256": file_sha256(REPO_ROOT / "uv.lock"),
        "inputs": {
            p.name: {"url": p.url, "sha256": p.sha256, "pinned_on": p.pinned_on}
            for p in sources.ALL_INPUTS
        },
        "packages": {
            n: metadata.version(n)
            for n in ("scikit-learn", "numpy", "shapely", "geopandas")
        },
        "python": sys.version,
        "platform": platform.platform(),
        "wall_clock_s": round(time.time() - started, 1),
        "cost_usd": 0.0,
        "status": "complete",
    }
    (tmp / "record.json").write_text(json.dumps(record, indent=1))
    publish(tmp, directory)
    return model


def main() -> None:
    """Fit or load the default demand model and print where it is."""
    _, directory = load_or_fit()
    report = json.loads((directory / "report.json").read_text())
    print(f"demand model: {directory.relative_to(REPO_ROOT)}")
    print(
        json.dumps({k: v for k, v in report.items() if k != "time_profile"}, indent=1)
    )


if __name__ == "__main__":
    main()
