"""Planar coordinates for San Francisco, in metres.

The city spans about 12 km, so a local equirectangular projection around a
fixed reference point is accurate enough for snapping and matching: over the
city's latitude range (37.70-37.83 degrees) the east-west scale varies by
under 0.2%. Segment lengths themselves come from OSMnx's great-circle
`length`, not from this projection.
"""

import math

import numpy as np
from jaxtyping import Float

REFERENCE_LON = -122.44
REFERENCE_LAT = 37.76
METRES_PER_DEGREE_LAT = 110_540.0
METRES_PER_DEGREE_LON = 111_320.0 * math.cos(math.radians(REFERENCE_LAT))


def lonlat_to_xy(
    lon: Float[np.ndarray, " n"], lat: Float[np.ndarray, " n"]
) -> tuple[Float[np.ndarray, " n"], Float[np.ndarray, " n"]]:
    """Project lon/lat (degrees) to local x east, y north (metres)."""
    x = (lon - REFERENCE_LON) * METRES_PER_DEGREE_LON
    y = (lat - REFERENCE_LAT) * METRES_PER_DEGREE_LAT
    return x, y


def bearing_deg(dx: float, dy: float) -> float:
    """Compass bearing of a direction (dx east, dy north): 0 north, 90 east."""
    return math.degrees(math.atan2(dx, dy)) % 360.0


def heading_change_deg(bearing_in: float, bearing_out: float) -> float:
    """Signed change of heading, in (-180, 180]: positive is a right turn."""
    change = (bearing_out - bearing_in) % 360.0
    return change - 360.0 if change > 180.0 else change
