"""Sample each step's new trips from the fitted demand model.

Decided (research/simulation/demand-model.md, items 6-11): the number of
requests in a step is Poisson(rate x step); each origin comes from the
period's origin mixture, and each destination from the destination mixture
with weights for the origin's district. Interpolation between periods
(agent's proposal, awaiting the author): each trip is drawn wholly from
period A or B, choosing B with probability alpha(t).

The sampler owns its generator, seeded by the day seed and nothing else, so a
given day has exactly the same requests whatever the policies do (common
random numbers, research/evaluation/days-seeds-and-statistics.md).
Points that fall off land (water, outside SF) are redrawn from the same
component.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from jaxtyping import Float, Int
from torch import Tensor

from cs238_robotaxis.demand.model import DemandModel
from cs238_robotaxis.demand.periods import period_blend


@dataclass(frozen=True)
class Requests:
    """New trips in one step (n of them)."""

    origin_xy_m: Float[Tensor, "n 2"]
    destination_xy_m: Float[Tensor, "n 2"]
    origin_district: Int[Tensor, " n"]
    destination_district: Int[Tensor, " n"]
    period: Int[Tensor, " n"]  # the period each trip was drawn from


class DemandSampler:
    """Draws requests step by step for one simulated day."""

    def __init__(self, model: DemandModel, day_seed: int) -> None:
        """Prepare tensors and the day's own generator."""
        self.model = model
        self._generator = torch.Generator().manual_seed(day_seed)

        def f64(a: np.ndarray) -> Tensor:
            return torch.as_tensor(a, dtype=torch.float64)

        self._origin_weights = f64(model.origin_weights)
        self._origin_means = f64(model.origin_means)
        self._origin_chol = f64(np.linalg.cholesky(model.origin_covariances))
        self._dest_means = f64(model.destination_means)
        self._dest_chol = f64(np.linalg.cholesky(model.destination_covariances))
        self._dest_weights = f64(model.destination_weights)
        self._grid = torch.as_tensor(model.raster_grid, dtype=torch.int64)
        self._raster_origin = f64(model.raster_origin_m)
        self._cell = model.raster_cell_m
        self._rate_times = model.rate_times_s
        self._rate = model.rate_per_s

    def rate_per_s(self, time_s: float) -> float:
        """Expected trips per second at simulation time `time_s`."""
        day = time_s % (24 * 3600.0)
        return float(np.interp(day, self._rate_times, self._rate))

    def district(self, xy: Float[Tensor, "n 2"]) -> Int[Tensor, " n"]:
        """District of each point, -1 off land."""
        cell = torch.floor((xy - self._raster_origin) / self._cell).to(torch.int64)
        rows, cols = self._grid.shape
        col, row = cell[:, 0], cell[:, 1]
        inside = (row >= 0) & (row < rows) & (col >= 0) & (col < cols)
        out = torch.full((len(xy),), -1, dtype=torch.int64)
        out[inside] = self._grid[row[inside], col[inside]]
        return out

    def step(self, time_s: float, step_s: float) -> Requests:
        """Requests appearing in [time_s, time_s + step_s)."""
        middle = time_s + step_s / 2.0
        expected = torch.tensor(self.rate_per_s(middle) * step_s, dtype=torch.float64)
        n = int(torch.poisson(expected, generator=self._generator))
        a, b, alpha = period_blend(middle)
        pick_b = torch.rand(n, generator=self._generator, dtype=torch.float64) < alpha
        period = torch.where(pick_b, torch.tensor(b), torch.tensor(a))

        origin_component = (
            torch.multinomial(
                self._origin_weights[period],
                1,
                replacement=True,
                generator=self._generator,
            ).flatten()
            if n
            else torch.zeros(0, dtype=torch.int64)
        )
        origin = self._draw(
            self._origin_means, self._origin_chol, period, origin_component
        )
        origin_district = self.district(origin)

        dest_weights = self._dest_weights[period, origin_district]
        dest_component = (
            torch.multinomial(
                dest_weights, 1, replacement=True, generator=self._generator
            ).flatten()
            if n
            else torch.zeros(0, dtype=torch.int64)
        )
        destination = self._draw(
            self._dest_means, self._dest_chol, period, dest_component
        )
        return Requests(
            origin, destination, origin_district, self.district(destination), period
        )

    def _draw(
        self, means: Tensor, chol: Tensor, period: Tensor, component: Tensor
    ) -> Tensor:
        """One point per trip from its component; off-land points are redrawn."""
        points = torch.empty((len(period), 2), dtype=torch.float64)
        todo = torch.arange(len(period))
        while len(todo) > 0:
            z = torch.randn(
                (len(todo), 2), generator=self._generator, dtype=torch.float64
            )
            p, k = period[todo], component[todo]
            drawn = means[p, k] + torch.einsum("nij,nj->ni", chol[p, k], z)
            points[todo] = drawn
            todo = todo[self.district(drawn) < 0]
        return points
