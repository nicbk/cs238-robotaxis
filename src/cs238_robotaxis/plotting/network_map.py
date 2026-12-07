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


# Short portal names for small figures (the full names are in network/config.py).
_SHORT_PORTAL = {
    "19th Ave at Holloway": "Holloway",
    "19th Ave at Noriega": "Noriega",
    "Geary at Park Presidio": "Park Presidio",
    "Geary at Masonic": "Masonic",
    "Geary at Van Ness": "Van Ness",
    "Geary at Kearny (Market)": "Kearny",
    "Mission at 16th St": "16th St",
    "Mission at 24th St": "24th St",
    "Mission at Ocean": "Mission/Ocean",
    "Ocean at Geneva": "Ocean/Geneva",
}
# Label offsets (points) that keep labels clear of the tunnel line.
_LABEL_OFFSET = {
    "Holloway": (-5, 0, "right"),
    "Noriega": (-5, 0, "right"),
    "Park Presidio": (-5, 3, "right"),
    "Masonic": (0, 5, "center"),
    "Van Ness": (0, 5, "center"),
    "Kearny": (4, 4, "left"),
    "16th St": (5, 0, "left"),
    "24th St": (5, 0, "left"),
    "Mission/Ocean": (5, -6, "left"),
    "Ocean/Geneva": (0, 8, "center"),
}


def plot_tunnel_layouts(
    panels: list[tuple[str, RoadNetwork]], path: Path, width_in: float = 6.5
) -> None:
    """Side-by-side maps of tunnel layouts, legible at report width.

    Made for a figure printed `width_in` wide (a full text width): faint
    streets, a thick tunnel, short portal labels, unlabelled depots, a shared
    legend and a 2 km scale bar, no axes. `panels` are (title, network).
    """
    plt.rcParams.update({"font.size": 8})
    fig, axes = plt.subplots(
        1, len(panels), figsize=(width_in, width_in * 0.5), dpi=300
    )
    for ax, (title, network) in zip(np.atleast_1d(axes), panels, strict=True):
        x, y = network.junction_x_m / 1000.0, network.junction_y_m / 1000.0
        start = np.stack([x[network.segment_from], y[network.segment_from]], axis=1)
        end = np.stack([x[network.segment_to], y[network.segment_to]], axis=1)
        lines = np.stack([start, end], axis=1)
        surface = network.segment_kind == SegmentKind.SURFACE
        tunnel = network.segment_kind == SegmentKind.TUNNEL
        ax.add_collection(
            LineCollection(
                list(lines[surface]), colors="#c9cdd3", linewidths=0.25, zorder=1
            )
        )
        ax.add_collection(
            LineCollection(
                list(lines[tunnel]), colors="#1f6fd1", linewidths=2.2, zorder=3
            )
        )
        p = network.portal_junction
        ax.scatter(
            x[p],
            y[p],
            s=22,
            marker="s",
            c="#1f6fd1",
            edgecolors="white",
            linewidths=0.6,
            zorder=4,
        )
        for i, name in enumerate(network.portal_name):
            short = _SHORT_PORTAL.get(name, name)
            dx, dy, ha = _LABEL_OFFSET.get(short, (4, 3, "left"))
            ax.annotate(
                short,
                (x[p[i]], y[p[i]]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7,
                color="#14305a",
                ha=ha,
                va="center",
            )
        d = network.depot_junction
        ax.scatter(
            x[d],
            y[d],
            s=26,
            marker="^",
            c="#c0392b",
            edgecolors="white",
            linewidths=0.6,
            zorder=4,
        )
        # 2 km scale bar, bottom right (clear of the tunnel's south end).
        x0, y0 = float(x.max()) - 2.3, float(y.min()) + 0.2
        ax.plot([x0, x0 + 2.0], [y0, y0], color="black", linewidth=1.2)
        ax.text(x0 + 1.0, y0 + 0.25, "2 km", ha="center", fontsize=7)
        ax.set_title(title, fontsize=9)
        ax.set_aspect("equal")
        ax.autoscale()
        ax.set_axis_off()
    handles = [
        plt.Line2D(
            [], [], color="#1f6fd1", linewidth=2.2, label="tunnel (twin, one-way)"
        ),
        plt.Line2D([], [], marker="s", linestyle="", color="#1f6fd1", label="portal"),
        plt.Line2D([], [], marker="^", linestyle="", color="#c0392b", label="depot"),
        plt.Line2D([], [], color="#c9cdd3", linewidth=1.0, label="street"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=4,
        frameon=False,
        fontsize=8,
        bbox_to_anchor=(0.5, 0.0),
    )
    fig.text(
        0.995,
        0.005,
        "Road data © OpenStreetMap contributors (ODbL)",
        ha="right",
        va="bottom",
        fontsize=5.5,
        color="#666666",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1), w_pad=0.5)
    fig.savefig(path)
    plt.close(fig)
