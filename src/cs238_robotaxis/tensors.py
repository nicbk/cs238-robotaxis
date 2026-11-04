"""Small typed helpers around torch tensors and numpy arrays."""

import numpy as np
from torch import Tensor


def int_list(values: Tensor | np.ndarray) -> list[int]:
    """A 1-D integer tensor or array as a list of Python ints.

    `Tensor.tolist()` is untyped in torch's stubs; this states the type once.
    Meant for short lists (routes, portals), not for per-vehicle data.
    """
    return [int(v) for v in values]
