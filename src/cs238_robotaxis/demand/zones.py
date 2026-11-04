"""Zones (TAZs), districts, and a raster for looking districts up fast.

Coordinates are local metres (cs238_robotaxis.geo). District ids are the
SFCTA's 12 SF districts, in the order of `DISTRICTS` below (the column order
of the trip-pattern matrix).
"""

# geopandas (and shapely) ship no complete type information, so their
# values are "unknown" to basedpyright. Only these checks are relaxed,
# in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from jaxtyping import Float, Int

from cs238_robotaxis.geo import lonlat_to_xy

# SF districts as named in the SFCTA trip-pattern rows; outside regions
# (South Bay, East Bay, North Bay) are not part of the simulated city.
DISTRICTS = (
    "Downtown",
    "SoMa",
    "N. Beach/Chinatown",
    "Western Market",
    "Mission/Potrero",
    "Noe/Glen/Bernal",
    "Marina/N. Heights",
    "Richmond",
    "Bayshore",
    "Outer Mission",
    "Hill Districts",
    "Sunset",
)


def column_key(name: str) -> str:
    """Trip-pattern column of a row label.

    For example 'Marina/N. Heights' -> 'marina_and_n_heights'.
    """
    return name.lower().replace(". ", "_").replace("/", "_and_").replace(" ", "_")


def _to_local(geometry: Any) -> Any:
    """A lon/lat shapely geometry projected to local metres."""
    from shapely.ops import transform

    def project(lon: Any, lat: Any, z: Any = None) -> tuple[Any, Any]:
        del z
        return lonlat_to_xy(
            np.asarray(lon, dtype=np.float64), np.asarray(lat, dtype=np.float64)
        )

    return transform(project, geometry)


def load_districts(path: Path) -> list[Any]:
    """The 12 SF district polygons (local metres), in `DISTRICTS` order."""
    from shapely.geometry import shape

    by_name = {r["dist15name"]: r for r in json.loads(path.read_text())}
    return [
        _to_local(shape(json.loads(by_name[name]["geometry"]))) for name in DISTRICTS
    ]


@dataclass(frozen=True)
class Zones:
    """The 981 TAZs: polygons in local metres and their district."""

    taz_id: Int[np.ndarray, " Z"]
    polygons: list[Any]
    district: Int[np.ndarray, " Z"]  # index into DISTRICTS, -1 if in none


def load_zones(taz_zip: Path, districts: list[Any]) -> Zones:
    """Read the TAZ shapefile and assign each TAZ to the district holding it."""
    import geopandas as gpd

    frame = gpd.read_file(f"zip://{taz_zip}").to_crs(epsg=4326).sort_values("TAZ")
    polygons = [_to_local(g) for g in frame.geometry]
    district = np.full(len(polygons), -1, dtype=np.int64)
    for z, polygon in enumerate(polygons):
        inside = polygon.representative_point()
        for d, area in enumerate(districts):
            if area.contains(inside):
                district[z] = d
                break
    return Zones(np.asarray(frame["TAZ"], dtype=np.int64), polygons, district)


@dataclass(frozen=True)
class DistrictRaster:
    """District id on a square grid: -1 outside the city (water, outside SF)."""

    x0_m: float
    y0_m: float
    cell_m: float
    grid: Int[np.ndarray, "rows cols"]

    def lookup(
        self, x_m: Float[np.ndarray, " n"], y_m: Float[np.ndarray, " n"]
    ) -> Int[np.ndarray, " n"]:
        """District of each point; -1 off the grid or outside every district."""
        col = np.floor((x_m - self.x0_m) / self.cell_m).astype(np.int64)
        row = np.floor((y_m - self.y0_m) / self.cell_m).astype(np.int64)
        rows, cols = self.grid.shape
        inside = (row >= 0) & (row < rows) & (col >= 0) & (col < cols)
        out = np.full(len(x_m), -1, dtype=np.int64)
        out[inside] = self.grid[row[inside], col[inside]]
        return out


def rasterize(districts: list[Any], cell_m: float) -> DistrictRaster:
    """District of each cell centre."""
    import shapely

    bounds = np.array([d.bounds for d in districts])
    x0, y0 = bounds[:, 0].min(), bounds[:, 1].min()
    x1, y1 = bounds[:, 2].max(), bounds[:, 3].max()
    cols = int(np.ceil((x1 - x0) / cell_m))
    rows = int(np.ceil((y1 - y0) / cell_m))
    cx, cy = np.meshgrid(
        x0 + (np.arange(cols) + 0.5) * cell_m, y0 + (np.arange(rows) + 0.5) * cell_m
    )
    grid = np.full(cx.shape, -1, dtype=np.int64)
    for d, area in enumerate(districts):
        grid[shapely.contains_xy(area, cx, cy)] = d
    return DistrictRaster(float(x0), float(y0), cell_m, grid)
