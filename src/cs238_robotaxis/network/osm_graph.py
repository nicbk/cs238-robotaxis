"""The San Francisco drive graph from the pinned OSM extract.

This follows the measured build in research/simulation/evidence/
build_sf_graph.py, which gave 10,048 junctions and 27,749 directed segments
on 2026-11-03: load the extract with OSMnx, keep drivable highway types,
clip to the city boundary, keep the largest strongly connected part, and
simplify so that nodes are junctions and dead ends.

OSMnx and shapely are imported inside the functions: they are only installed
with the `network-build` dependency group, and nothing else in the package
needs them.
"""

# OSMnx (and networkx) has no complete type information, so values coming from it are
# "unknown" to basedpyright. Only those three checks are relaxed, in this file
# only; everything else stays strict (research/coding-conventions/index.md).
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false

from __future__ import annotations

import gzip
import json
import os
import pickle
import shutil
from importlib import metadata
from pathlib import Path
from typing import Any

import networkx as nx

from cs238_robotaxis.records.cache_key import canonical_json, sha256_hex

# OSM way tags kept on graph edges, beyond OSMnx's defaults: the per-direction
# lane counts, used by lanes.py.
EXTRA_WAY_TAGS = ("lanes:forward", "lanes:backward")


def load_city_boundary(geojson_path: Path) -> Any:
    """The city boundary polygon (shapely MultiPolygon, lon/lat)."""
    from shapely.geometry import shape

    collection = json.loads(geojson_path.read_text())
    return shape(collection["features"][0]["geometry"])


def cached_drive_graph(
    osm_gz: Path,
    osm_sha256: str,
    boundary_geojson: Path,
    boundary_sha256: str,
    highway_types: tuple[str, ...],
    work_dir: Path,
) -> nx.MultiDiGraph[Any]:
    """`build_drive_graph`, cached in `work_dir` under a key of all its inputs.

    Parsing the 870 MB XML takes about five minutes, so the simplified graph
    is kept and reused while the extract, boundary, highway types, extra tags
    and OSMnx version are unchanged.
    """
    key = sha256_hex(
        canonical_json(
            {
                "osm": osm_sha256,
                "boundary": boundary_sha256,
                "highway_types": list(highway_types),
                "extra_way_tags": list(EXTRA_WAY_TAGS),
                "osmnx": metadata.version("osmnx"),
            }
        )
    )
    path = work_dir / f"drive_graph_{key[:16]}.pkl"
    if path.exists():
        with path.open("rb") as f:
            return pickle.load(f)
    graph = build_drive_graph(osm_gz, boundary_geojson, highway_types, work_dir)
    partial = path.with_suffix(f".partial-{os.getpid()}")
    with partial.open("wb") as f:
        pickle.dump(graph, f, protocol=pickle.HIGHEST_PROTOCOL)
    partial.replace(path)
    return graph


def filtered_xml_path(work_dir: Path, highway_types: tuple[str, ...]) -> Path:
    """Where the extract filtered to `highway_types` is kept."""
    digest = sha256_hex(canonical_json(list(highway_types)))[:12]
    return work_dir / f"drive_ways_{digest}.osm"


def filter_osm_xml(source: Path, target: Path, highway_types: set[str]) -> None:
    """Copy only ways with a kept `highway` tag, and the nodes they use.

    Streams the XML twice (ways first, to learn which nodes are needed), so
    memory stays small: only the set of needed node ids is held.
    """
    import xml.etree.ElementTree as ET

    needed: set[str] = set()
    for _, element in ET.iterparse(source, events=("end",)):
        if element.tag == "way":
            if _way_highway(element) in highway_types:
                needed.update(nd.attrib["ref"] for nd in element.iter("nd"))
            element.clear()
        elif element.tag == "node":
            element.clear()

    with target.open("wb") as out:
        out.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6">\n')
        for _, element in ET.iterparse(source, events=("end",)):
            if element.tag == "node":
                if element.attrib.get("id") in needed:
                    out.write(ET.tostring(element))
                element.clear()
            elif element.tag == "way":
                if _way_highway(element) in highway_types:
                    out.write(ET.tostring(element))
                element.clear()
            elif element.tag == "relation":
                element.clear()
        out.write(b"</osm>\n")


def _way_highway(way: Any) -> str | None:
    for tag in way.iter("tag"):
        if tag.attrib.get("k") == "highway":
            return tag.attrib.get("v")
    return None


def build_drive_graph(
    osm_gz: Path, boundary_geojson: Path, highway_types: tuple[str, ...], work_dir: Path
) -> nx.MultiDiGraph[Any]:
    """Build the simplified, strongly connected drive graph, in lon/lat.

    Args:
        osm_gz: the pinned BBBike extract.
        boundary_geojson: the pinned city boundary.
        highway_types: OSM `highway` values to keep.
        work_dir: scratch directory for the decompressed XML.

    Returns:
        An OSMnx MultiDiGraph. Node attributes include `x` (lon), `y` (lat) and
        `highway`; edge attributes include `length` (m), `oneway`, `reversed`,
        `lanes`, `name`, `highway`, `osmid` and, for curved segments,
        `geometry`.
    """
    import osmnx as ox

    ox.settings.useful_tags_way = list(
        dict.fromkeys([*ox.settings.useful_tags_way, *EXTRA_WAY_TAGS])
    )
    work_dir.mkdir(parents=True, exist_ok=True)
    xml_path = work_dir / "SanFrancisco.osm"
    if not xml_path.exists():
        # Decompress to a private file, then rename: a concurrent build never
        # reads a half-written XML (rename is atomic on one filesystem).
        partial = xml_path.with_suffix(f".partial-{os.getpid()}")
        with gzip.open(osm_gz, "rb") as src, partial.open("wb") as dst:
            shutil.copyfileobj(src, dst, length=1 << 24)
        partial.replace(xml_path)

    # Loading the whole extract into OSMnx peaks above 14 GB, more than this
    # session has, because it holds every footpath and the neighbouring
    # cities in BBBike's rectangle. Keeping only the ways OSMnx would keep
    # below, and their nodes, gives the same graph at a fraction of the
    # memory.
    filtered_path = filtered_xml_path(work_dir, highway_types)
    if not filtered_path.exists():
        partial = filtered_path.with_suffix(f".partial-{os.getpid()}")
        filter_osm_xml(xml_path, partial, set(highway_types))
        partial.replace(filtered_path)

    graph = ox.graph_from_xml(filtered_path, simplify=False, retain_all=True)
    keep = set(highway_types)

    def is_kept(highway: str | list[str] | None) -> bool:
        values = highway if isinstance(highway, list) else [highway]
        return any(value in keep for value in values)

    drop = [
        (u, v, k)
        for u, v, k, data in graph.edges(keys=True, data=True)
        if not is_kept(data.get("highway"))
    ]
    graph.remove_edges_from(drop)
    graph.remove_nodes_from([n for n in list(graph.nodes) if graph.degree(n) == 0])
    graph = ox.truncate.truncate_graph_polygon(
        graph, load_city_boundary(boundary_geojson), truncate_by_edge=True
    )
    graph = ox.truncate.largest_component(graph, strongly=True)
    return ox.simplify_graph(graph)
