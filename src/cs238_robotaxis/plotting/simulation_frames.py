"""Frames of the running simulation: how full the streets are, cars, robotaxis."""

from __future__ import annotations

# matplotlib is only partly typed; relaxed in this file only.
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap

from cs238_robotaxis.network.road_network import RoadNetwork, SegmentKind
from cs238_robotaxis.policies.scripted_day import ScriptedDay, TaxiState
from cs238_robotaxis.simulation.simulator import VehicleState

# How full a street is (vehicles on it / vehicles it can hold): empty streets
# stay dark, filling streets turn amber, then red; 60% full or more is reddest.
FULLNESS = LinearSegmentedColormap.from_list(
    "fullness", ["#283241", "#f2b134", "#e4572e", "#ff1f4b"]
)
FULL_AT = 0.6
BACKGROUND = "#0f1720"
PANEL = {
    "boxstyle": "round,pad=0.5",
    "facecolor": BACKGROUND,
    "edgecolor": "#334155",
    "alpha": 0.92,
}
LEGEND = (
    "streets: dark = empty, amber to red = filling up     dots: white = private car, "
    "cyan = empty robotaxi, pink = robotaxi with passenger     blue: tunnel"
)


class FrameRenderer:
    """Draws one PNG per call; the street geometry is prepared once."""

    def __init__(
        self,
        network: RoadNetwork,
        directory: Path,
        print_width_in: float | None = None,
    ) -> None:
        """Prepare segment endpoints in kilometres.

        `print_width_in` draws each frame at that printed width instead of
        the 10.8 in video size: streets and dots shrink with the frame, so it
        looks the same as the video frame scaled down. The clock, counters,
        title and legend are left out, so nothing covers the map; a figure
        prints them at legible sizes (the counts are in the saved vehicles).
        """
        self.network = network
        self.print_width_in = print_width_in
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        x, y = network.junction_x_m / 1000.0, network.junction_y_m / 1000.0
        self.start = np.stack(
            [x[network.segment_from], y[network.segment_from]], axis=1
        )
        self.end = np.stack([x[network.segment_to], y[network.segment_to]], axis=1)
        self.surface = network.segment_kind == int(SegmentKind.SURFACE)
        self.tunnel = network.segment_kind == int(SegmentKind.TUNNEL)
        self.frames = 0

    def render(self, day: ScriptedDay) -> None:
        """Draw the current state of `day` to the next frame file."""
        sim, net = day.sim, self.network
        state = sim.vehicle_state.numpy()
        on_road = (state == int(VehicleState.TRAVELLING)) | (
            state == int(VehicleState.QUEUED)
        )
        segment_of = sim.vehicle_segment.numpy()
        occupancy = np.bincount(segment_of[on_road], minlength=net.num_segments)
        storage = sim.net.segment_storage.numpy()
        fullness = np.clip(occupancy / storage / FULL_AT, 0.0, 1.0)

        printing = self.print_width_in is not None
        size_in = self.print_width_in if self.print_width_in is not None else 10.8
        k = size_in / 10.8  # line widths scale with k, marker areas with k**2
        fig, ax = plt.subplots(figsize=(size_in, size_in), dpi=600 if printing else 100)
        fig.patch.set_facecolor(BACKGROUND)
        ax.set_facecolor(BACKGROUND)
        lines = np.stack([self.start, self.end], axis=1)
        s = self.surface
        width = (
            k
            * (0.35 + 0.35 * np.minimum(net.segment_lanes[s], 3))
            * (1 + 1.5 * fullness[s])
        )
        streets = LineCollection(
            list(lines[s]), colors=FULLNESS(fullness[s]), linewidths=width, zorder=1
        )
        ax.add_collection(streets)
        if self.tunnel.any():
            tunnel = LineCollection(
                list(lines[self.tunnel]),
                colors="#3b82f6",
                linewidths=4 * k,
                alpha=0.6,
                zorder=2,
            )
            ax.add_collection(tunnel)

        position, cars, empty, carrying, _ = vehicle_positions(
            day, self.start, self.end
        )
        ax.scatter(
            *position[cars].T,
            s=1.0 * k * k,
            c="#cbd5e1",
            alpha=0.7,
            linewidths=0,
            zorder=3,
        )
        ax.scatter(*position[empty].T, s=7 * k * k, c="#22d3ee", linewidths=0, zorder=4)
        ax.scatter(
            *position[carrying].T, s=7 * k * k, c="#f472b6", linewidths=0, zorder=5
        )

        clock = (sim.time_s / 3600.0 + 3.0) % 24.0
        hours, minutes = int(clock), round((clock % 1) * 60) % 60
        waiting = len(day._pending)  # pyright: ignore[reportPrivateUsage]
        info = (
            f"private cars on the road    {int(cars.sum()):7,d}\n"
            f"robotaxis, empty            {int(empty.sum()):7,d}\n"
            f"robotaxis, with passenger   {int(carrying.sum()):7,d}\n"
            f"humans waiting for a robotaxi {waiting:5,d}"
        )
        if printing:  # the map only: the figure prints clock and counts
            self._finish(fig, ax)
            return
        for y, words, color, size in (
            (0.97, f"{hours:02d}:{minutes:02d}", "white", 26),
            (0.885, info, "#d0d6de", 10),
        ):
            ax.text(
                0.02,
                y,
                words,
                transform=ax.transAxes,
                va="top",
                family="monospace",
                zorder=10,
                color=color,
                fontsize=size,
                bbox=PANEL,
            )
        ax.text(
            0.98,
            0.97,
            "Simulated San Francisco weekday",
            transform=ax.transAxes,
            color="#d0d6de",
            fontsize=12,
            ha="right",
            va="top",
        )
        ax.text(
            0.5,
            0.012,
            LEGEND,
            transform=ax.transAxes,
            color="#9aa4b2",
            fontsize=8,
            ha="center",
            zorder=10,
        )
        self._finish(fig, ax)

    def _finish(self, fig: Any, ax: Any) -> None:
        ax.set_xlim(self.start[:, 0].min() - 0.3, self.start[:, 0].max() + 0.3)
        ax.set_ylim(self.start[:, 1].min() - 0.3, self.start[:, 1].max() + 0.3)
        ax.set_aspect("equal")
        ax.axis("off")
        fig.subplots_adjust(0, 0, 1, 1)
        fig.savefig(
            self.directory / f"frame_{self.frames:05d}.png", facecolor=BACKGROUND
        )
        plt.close(fig)
        self.frames += 1


def vehicle_positions(
    day: ScriptedDay, start: np.ndarray, end: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Where every vehicle on the road is, and what it is.

    Args:
        day: the running day.
        start: (S, 2) km coordinates of each segment's start.
        end: (S, 2) km coordinates of each segment's end.

    Returns:
        positions (N, 2) km, interpolated along each vehicle's segment
        (queued vehicles near its end), and three (N,) masks: private cars,
        empty robotaxis, robotaxis carrying a passenger; and each vehicle's
        segment (N,).
    """
    sim = day.sim
    state = sim.vehicle_state.numpy()
    on_road = (state == int(VehicleState.TRAVELLING)) | (
        state == int(VehicleState.QUEUED)
    )
    segment_of = sim.vehicle_segment.numpy()
    slots = np.flatnonzero(on_road)
    segment = segment_of[slots]
    travel = sim.net.segment_travel_time_s.numpy()[segment]
    entered = sim.vehicle_entered_s.numpy()[slots]
    fraction = np.clip((sim.time_s - entered) / travel, 0.0, 1.0)
    fraction = np.where(state[slots] == int(VehicleState.QUEUED), 0.97, fraction)
    position = start[segment] + fraction[:, None] * (end[segment] - start[segment])
    taxi = day._slot_taxi[slots]  # pyright: ignore[reportPrivateUsage]
    is_taxi = taxi >= 0
    carrying = np.zeros(len(slots), dtype=bool)
    carrying[is_taxi] = day.taxi_state[taxi[is_taxi]] == int(TaxiState.CARRYING)
    cars, empty = ~is_taxi, is_taxi & ~carrying
    return position, cars, empty, carrying, segment
