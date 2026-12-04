"""Build the road network once, cache it, and report what was built.

Run:

    uv run --group network-build python -m cs238_robotaxis.network.build

The result is stored in `data/network/<cache key>/` with `record.json`
written last, as the completion marker. A second run with the same config,
code and inputs returns the stored network without rebuilding
(AGENTS.md, "Never pay twice for the same result").
"""

from __future__ import annotations

import collections
import dataclasses
import json
import platform
import sys
import time
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np

from cs238_robotaxis.network import sources
from cs238_robotaxis.network.config import DEFAULT, NetworkBuildConfig
from cs238_robotaxis.network.road_network import (
    JunctionKind,
    RoadNetwork,
    SegmentKind,
    count,
)
from cs238_robotaxis.records.cache_key import (
    REPO_ROOT,
    cache_key,
    code_version,
    file_sha256,
)
from cs238_robotaxis.records.write_once import publish, scratch_dir

NETWORK_DIR = REPO_ROOT / "data" / "network"
WORK_DIR = REPO_ROOT / "data" / "work"


def network_key(config: NetworkBuildConfig) -> str:
    """Cache key of the network built with `config` from the pinned inputs."""
    inputs = {p.name: p.sha256 for p in sources.ALL_INPUTS}
    return cache_key("network", dataclasses.asdict(config), inputs)


def load_or_build(config: NetworkBuildConfig = DEFAULT) -> tuple[RoadNetwork, Path]:
    """The network for `config`, from the cache if present, else built now."""
    key = network_key(config)
    directory = NETWORK_DIR / key
    if (directory / "record.json").exists():
        return RoadNetwork.load(directory), directory
    return _build(config, key, directory), directory


def _build(config: NetworkBuildConfig, key: str, directory: Path) -> RoadNetwork:
    from cs238_robotaxis.network import (
        lanes,
        osm_graph,
        signals,
        sites,
        speed_limits,
        stop_signs,
        tunnels,
    )
    from cs238_robotaxis.network.assemble import assemble
    from cs238_robotaxis.network.consolidate import merge_close_junctions
    from cs238_robotaxis.network.control import apply_stop_control
    from cs238_robotaxis.network.geometry import segment_polyline

    started = time.time()
    paths = {p.name: sources.fetch(p) for p in sources.ALL_INPUTS}
    report: dict[str, Any] = {}

    _log("loading the OSM drive graph", started)
    graph = osm_graph.cached_drive_graph(
        paths[sources.OSM_EXTRACT.name],
        sources.OSM_EXTRACT.sha256,
        paths[sources.CITY_BOUNDARY.name],
        sources.CITY_BOUNDARY.sha256,
        config.drive_highway_types,
        WORK_DIR,
    )
    _log("merging junctions that are close together", started)
    graph, report["junction_merge"] = merge_close_junctions(
        graph, config.junction_merge_distance_m
    )
    _log("matching lanes and speed limits", started)
    report["surface_graph"] = {
        "junctions": graph.number_of_nodes(),
        "segments": graph.number_of_edges(),
    }

    # Lanes and speed limits on every surface segment.
    lines, limits = speed_limits.load_sfmta_lines(
        paths[sources.SFMTA_SPEED_LIMITS.name]
    )
    matcher = speed_limits.SpeedLimitMatcher(
        lines,
        limits,
        config.speed_limit_match_distance_m,
        config.speed_limit_match_angle_deg,
        config.sfmta_no_limit_values,
        config.default_speed_limit_mph,
    )
    report["lane_sources"] = lanes.assign_lanes(
        graph, config.default_lanes_per_direction
    )
    source_counts: collections.Counter[str] = collections.Counter()
    lane_counts: collections.Counter[int] = collections.Counter()
    for u, v, data in graph.edges(data=True):
        data["kind"] = "surface"
        match = matcher.match(segment_polyline(graph, u, v, data))
        data["speed_mph"] = match.limit_mph
        data["speed_source"] = match.source
        source_counts[match.source] += 1
        lane_counts[data["lanes_per_direction"]] += 1
    report["speed_limit_sources"] = dict(source_counts)
    report["lanes_per_direction"] = {str(k): v for k, v in sorted(lane_counts.items())}

    _log("attaching signals", started)
    # Signals: groups of surface junctions per operating SFMTA signal.
    operating = signals.load_operating_signals(
        paths[sources.SFMTA_SIGNALS.name], config.signal_types
    )
    surface_nodes = list(graph.nodes)
    from cs238_robotaxis.geo import lonlat_to_xy

    jx, jy = lonlat_to_xy(
        np.array([graph.nodes[n]["x"] for n in surface_nodes], dtype=np.float64),
        np.array([graph.nodes[n]["y"] for n in surface_nodes], dtype=np.float64),
    )
    junction_signal, unmatched = signals.assign_signal_groups(
        np.stack([jx, jy], axis=1),
        signals.signal_xy(operating),
        config.signal_attach_radius_m,
    )
    used = sorted({int(s) for s in junction_signal if s >= 0})
    renumber = {old: new for new, old in enumerate(used)}
    junction_signal_by_node = {
        node: renumber[int(s)]
        for node, s in zip(surface_nodes, junction_signal, strict=True)
        if s >= 0
    }
    report["signals"] = {
        "operating_sfmta_signals": len(operating),
        "attached": len(used),
        "unmatched": [
            {
                "object_id": operating[i].sfmta_id,
                "name": operating[i].name,
                "lon": operating[i].lon,
                "lat": operating[i].lat,
            }
            for i in (int(j) for j in unmatched)
        ],
        "signalled_junctions": len(junction_signal_by_node),
    }

    _log("snapping portals and depots, adding tunnels", started)
    # Portals and depots, then the tunnels.
    snapped_portals = [sites.snap_site(graph, site) for site in config.portals]
    snapped_depots = [sites.snap_site(graph, site) for site in config.depots]
    portal_nodes = [s.node for s in snapped_portals]
    # A portal junction with no signal of its own joins the nearest attached
    # SFMTA signal within `portal_signal_attach_radius_m` (decision 6 in
    # research/simulation/road-network.md): every portal is at a major
    # signalled intersection, but at Geary/Kearny/Market the signal record
    # sits on the neighbouring junction of the same five-way intersection,
    # 36 m away.
    signal_xy_attached = signals.signal_xy([operating[i] for i in used])
    joined: list[dict[str, Any]] = []
    for node in portal_nodes:
        if node in junction_signal_by_node:
            continue
        px, py = lonlat_to_xy(
            np.array([graph.nodes[node]["x"]]), np.array([graph.nodes[node]["y"]])
        )
        distance = np.hypot(
            signal_xy_attached[:, 0] - px[0], signal_xy_attached[:, 1] - py[0]
        )
        nearest = int(np.argmin(distance))
        if distance[nearest] <= config.portal_signal_attach_radius_m:
            junction_signal_by_node[node] = nearest
            joined.append(
                {
                    "osm_node": node,
                    "signal": operating[used[nearest]].name,
                    "distance_m": round(float(distance[nearest]), 1),
                }
            )
    report["portal_signals_joined"] = joined
    report["portals"] = [
        {
            "name": s.site.name,
            "osm_node": s.node,
            "candidates": s.candidates,
            "signalled": s.node in junction_signal_by_node,
        }
        for s in snapped_portals
    ]
    report["depots"] = [
        {
            "name": s.site.name,
            "osm_node": s.node,
            "candidates": s.candidates,
            "snap_distance_m": round(s.snap_distance_m, 1),
        }
        for s in snapped_depots
    ]
    tunnel_nodes: dict[str, list[int]] = {"inbound": [], "outbound": []}
    if config.tunnels:
        tunnel_nodes = tunnels.add_tunnels(
            graph,
            portal_nodes,
            config.tunnel_speed_limit_mph,
            config.ramp_length_m,
            config.ramp_speed_limit_mph,
            loop=config.tunnel_loop,
        )

    _log("assembling arrays", started)
    network = assemble(
        graph,
        junction_signal_by_node,
        np.array([operating[i].lon for i in used], dtype=np.float64),
        np.array([operating[i].lat for i in used], dtype=np.float64),
        tuple(operating[i].name for i in used),
        tuple(operating[i].sfmta_id for i in used),
        portal_nodes,
        tuple(s.site.name for s in snapped_portals),
        tunnel_nodes,
        [s.node for s in snapped_depots],
        tuple(s.site.name for s in snapped_depots),
        config.tunnel_min_headway_s,
        config.straight_max_deg,
        config.u_turn_min_deg,
    )
    _log("attaching stop signs", started)
    signs = stop_signs.load_stop_signs(paths[sources.SFMTA_STOP_SIGNS.name])
    sign_stopped, unmatched_signs = stop_signs.match_stop_signs(
        signs,
        np.stack([network.junction_x_m, network.junction_y_m], axis=1),
        network.junction_kind == int(JunctionKind.SURFACE),
        network.segment_to,
        network.segment_end_bearing_deg,
        network.segment_kind == int(SegmentKind.SURFACE),
        config.stop_sign_attach_radius_m,
        config.stop_sign_max_angle_deg,
    )
    network, control_report = apply_stop_control(network, sign_stopped)
    reasons = collections.Counter(reason for _, reason in unmatched_signs)
    report["stop_signs"] = {
        "signs_with_location": len(signs),
        "unmatched": dict(reasons),
        **control_report,
        "unmatched_sample": [
            {"object_id": s.object_id, "name": s.name, "reason": r}
            for s, r in unmatched_signs[:50]
        ],
    }
    report["network"] = network.summary()
    report["turns"] = {
        name: count(network.movement_turn == value)
        for name, value in (("straight", 0), ("left", 1), ("right", 2), ("u_turn", 3))
    }

    _log("saving", started)
    tmp = scratch_dir(directory)
    network.save(tmp)
    (tmp / "report.json").write_text(json.dumps(report, indent=1, default=str))
    from cs238_robotaxis.plotting.network_map import plot_network

    plot_network(network, tmp / "network_map.png")
    record = {
        "stage": "network",
        "key": key,
        "config": dataclasses.asdict(config),
        "code": code_version(),
        "uv_lock_sha256": file_sha256(REPO_ROOT / "uv.lock"),
        "inputs": {
            p.name: {"url": p.url, "sha256": p.sha256, "pinned_on": p.pinned_on}
            for p in sources.ALL_INPUTS
        },
        "packages": {
            name: metadata.version(name)
            for name in ("osmnx", "networkx", "numpy", "shapely", "scipy")
        },
        "python": sys.version,
        "platform": platform.platform(),
        "wall_clock_s": round(time.time() - started, 1),
        "cost_usd": 0.0,
        "status": "complete",
    }
    (tmp / "record.json").write_text(json.dumps(record, indent=1, default=str))
    publish(tmp, directory)
    return network


def _log(step: str, started: float) -> None:
    """Progress to stderr: elapsed time and peak memory so far."""
    import resource

    peak_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2
    print(
        f"[{time.time() - started:6.0f} s, peak {peak_gb:4.1f} GB] {step}",
        file=sys.stderr,
        flush=True,
    )


def main() -> None:
    """Build or load the default network and print where it is and what it holds."""
    network, directory = load_or_build(DEFAULT)
    record = json.loads((directory / "record.json").read_text())
    print(f"network: {directory.relative_to(REPO_ROOT)}")
    print(f"built in {record['wall_clock_s']} s on {record['platform']}")
    print(json.dumps(network.summary(), indent=1))
    print(f"report: {(directory / 'report.json').relative_to(REPO_ROOT)}")
    print(f"map: {(directory / 'network_map.png').relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
