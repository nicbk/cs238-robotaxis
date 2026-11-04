"""Unit conversions used across the simulator.

The simulator works in SI units internally: metres, seconds, and metres per
second. Source data arrive in US units (speed limits in mph from the SFMTA
and OSM; the tunnel's 35 mph), so conversion happens once, at the boundary
where data are read, through the functions here.
"""

from jaxtyping import Float
from torch import Tensor

METRES_PER_MILE = 1609.344
"""Exact, by the international definition of the mile (1959)."""

SECONDS_PER_HOUR = 3600.0


def mph_to_metres_per_second(
    speed_mph: Float[Tensor, " segments"],
) -> Float[Tensor, " segments"]:
    """Convert speeds from miles per hour to metres per second.

    Args:
        speed_mph: one speed per road segment, in miles per hour.

    Returns:
        The same speeds in metres per second, same shape and dtype.
    """
    return speed_mph * (METRES_PER_MILE / SECONDS_PER_HOUR)
