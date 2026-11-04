"""Gaussian mixtures fitted to zone densities, and origin-dependent weights.

Decided (research/scenario-and-data/demand-fit.md, decisions 5 and 6):
origins and destinations per period follow Gaussian mixtures fitted by EM to
points sampled inside the TAZ polygons in proportion to each TAZ's weight;
destination components are shared, and their weights depend on the origin's
district, fitted so the district-to-district matrix matches the target.
"""

# scikit-learn (and shapely) ship no complete type information, so their
# values are "unknown" to basedpyright. Only these checks are relaxed,
# in this file only.
# pyright: reportMissingTypeStubs=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from jaxtyping import Float, Int

from cs238_robotaxis.demand.zones import DistrictRaster


@dataclass(frozen=True)
class Mixture:
    """A 2-D Gaussian mixture in local metres."""

    weights: Float[np.ndarray, " K"]
    means: Float[np.ndarray, "K 2"]
    covariances: Float[np.ndarray, "K 2 2"]


def points_in_zones(
    polygons: list[Any],
    zone_weight: Float[np.ndarray, " Z"],
    count: int,
    rng: np.random.Generator,
) -> Float[np.ndarray, "count 2"]:
    """`count` points, each zone getting a share proportional to its weight.

    Points are uniform inside each zone's polygon (rejection from its
    bounding box).
    """
    import shapely

    per_zone = rng.multinomial(count, zone_weight / zone_weight.sum())
    chunks: list[np.ndarray] = []
    for polygon, n in zip(polygons, per_zone, strict=True):
        if n == 0:
            continue
        x0, y0, x1, y1 = polygon.bounds
        found: list[np.ndarray] = []
        need = int(n)
        while need > 0:
            trial = rng.uniform((x0, y0), (x1, y1), size=(max(4 * need, 16), 2))
            keep = trial[shapely.contains_xy(polygon, trial[:, 0], trial[:, 1])][:need]
            found.append(keep)
            need -= len(keep)
        chunks.append(np.concatenate(found))
    return np.concatenate(chunks)


def fit_mixture(
    points: Float[np.ndarray, "n 2"], components: int, seed: int
) -> Mixture:
    """EM fit with scikit-learn's GaussianMixture (full covariances)."""
    from sklearn.mixture import GaussianMixture

    model = GaussianMixture(
        components, covariance_type="full", random_state=seed, max_iter=300
    )
    model.fit(points)
    return Mixture(
        np.asarray(model.weights_, dtype=np.float64),
        np.asarray(model.means_, dtype=np.float64),
        np.asarray(model.covariances_, dtype=np.float64),
    )


def held_out_log_likelihood(
    train: np.ndarray, test: np.ndarray, components: int, seed: int
) -> float:
    """Mean log-likelihood per held-out point of a mixture fitted on `train`."""
    from sklearn.mixture import GaussianMixture

    model = GaussianMixture(
        components, covariance_type="full", random_state=seed, max_iter=300
    )
    model.fit(train)
    return float(model.score(test))


def component_district_mass(
    mixture: Mixture,
    raster: DistrictRaster,
    districts: int,
    rng: np.random.Generator,
    samples: int = 20_000,
) -> Float[np.ndarray, "K D"]:
    """Share of each component's on-land mass in each district.

    Sampling rejects points off land and redraws from the same component, so
    a component's district distribution is its mass over land, renormalized.
    """
    mass = np.zeros((len(mixture.weights), districts))
    for k in range(len(mixture.weights)):
        points = rng.multivariate_normal(
            mixture.means[k], mixture.covariances[k], size=samples
        )
        district = raster.lookup(points[:, 0], points[:, 1])
        counts = np.bincount(district[district >= 0], minlength=districts).astype(
            np.float64
        )
        mass[k] = counts / max(counts.sum(), 1.0)
    return mass


def weights_for_target_rows(
    mass: Float[np.ndarray, "K D"],
    prior: Float[np.ndarray, " K"],
    target: Float[np.ndarray, "R D"],
    iterations: int = 2_000,
) -> Float[np.ndarray, "R K"]:
    """Component weights per row so that sum_k w[r, k] mass[k] matches target[r].

    EM for mixture weights with fixed components: it minimizes the KL
    divergence from each target row to the mixture's district distribution,
    starting from the fitted weights `prior`.
    """
    weights = np.tile(prior / prior.sum(), (len(target), 1))
    for _ in range(iterations):
        model = weights @ mass  # (R, D)
        ratio = target / np.maximum(model, 1e-300)
        weights = weights * (ratio @ mass.T)
        weights /= weights.sum(axis=1, keepdims=True)
    return weights


def district_of_zone_weights(
    zone_weight: Float[np.ndarray, " Z"],
    zone_district: Int[np.ndarray, " Z"],
    districts: int,
) -> Float[np.ndarray, " D"]:
    """Sum of zone weights per district."""
    inside = zone_district >= 0
    return np.bincount(
        zone_district[inside], weights=zone_weight[inside], minlength=districts
    )
