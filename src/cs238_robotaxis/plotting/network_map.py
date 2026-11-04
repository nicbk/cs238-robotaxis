"""A map of the built network, for checking it by eye."""

# matplotlib has no complete type information, so values coming from it are
# "unknown" to basedpyright. Only those three checks are relaxed, in this file
# only; everything else stays strict (research/coding-conventions/index.md).
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # files only; no display in the cloud session

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

from cs238_robotaxis.network.road_network import (
    JunctionControl,
    RoadNetwork,
    SegmentKind,
)


def plot_network(network: RoadNetwork, path: Path) -> None:
    """Draw surface streets, signals, tunnels, portals and depots to `path`.

    Segments are drawn as straight lines between their junctions (curves are
    not kept in the arrays); that is enough to see the layout.
    """
    x, y = network.junction_x_m / 1000.0, network.junction_y_m / 1000.0
    start = np.stack([x[network.segment_from], y[network.segment_from]], axis=1)
    end = np.stack([x[network.segment_to], y[network.segment_to]], axis=1)
    lines = np.stack([start, end], axis=1)
    surface = network.segment_kind == SegmentKind.SURFACE
    tunnel = network.segment_kind == SegmentKind.TUNNEL

    fig, ax = plt.subplots(figsize=(11, 11), dpi=150)
    ax.add_collection(
        LineCollection(
            list(lines[surface]), colors="#b9bec7", linewidths=0.35, zorder=1
        )
    )
    all_way = network.junction_control == int(JunctionControl.ALL_WAY_STOP)
    ax.scatter(
        x[all_way],
        y[all_way],
        s=1.5,
        c="#8e44ad",
        linewidths=0,
        zorder=2,
        label="all-way stop",
    )
    signalled = network.junction_signal >= 0
    ax.scatter(
        x[signalled],
        y[signalled],
        s=2,
        c="#e0a100",
        linewidths=0,
        zorder=2,
        label="signalled junction",
    )
    ax.add_collection(
        LineCollection(list(lines[tunnel]), colors="#1f6fd1", linewidths=3.0, zorder=3)
    )
    ax.plot([], [], color="#1f6fd1", linewidth=3.0, label="tunnel (twin, one-way)")
    p = network.portal_junction
    ax.scatter(
        x[p],
        y[p],
        s=60,
        marker="s",
        c="#1f6fd1",
        edgecolors="white",
        zorder=4,
        label="portal",
    )
    for i, name in enumerate(network.portal_name):
        ax.annotate(
            name,
            (x[p[i]], y[p[i]]),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8,
            color="#1f3f70",
        )
    d = network.depot_junction
    ax.scatter(
        x[d],
        y[d],
        s=80,
        marker="^",
        c="#c0392b",
        edgecolors="white",
        zorder=4,
        label="depot",
    )
    for i, name in enumerate(network.depot_name):
        ax.annotate(
            name,
            (x[d[i]], y[d[i]]),
            xytext=(6, -10),
            textcoords="offset points",
            fontsize=8,
            color="#7b241c",
        )
    summary = network.summary()
    junctions = f"{summary['junctions_surface']:,} junctions"
    streets = f"{summary['segments_surface']:,} street segments"
    signals = f"{summary['signals']:,} signals"
    ax.set_title(
        f"San Francisco simulation network: {junctions}, {streets}, {signals}",
        fontsize=11,
    )
    ax.set_xlabel("km east of reference point")
    ax.set_ylabel("km north of reference point")
    ax.set_aspect("equal")
    ax.autoscale()
    ax.legend(loc="lower left", fontsize=8, frameon=True)
    ax.text(
        0.99,
        0.005,
        "Road data © OpenStreetMap contributors (ODbL); "
        "signals and stop signs SFMTA (PDDL)",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=7,
        color="#555555",
    )
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
