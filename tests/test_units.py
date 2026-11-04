"""Known-answer checks for unit conversions, and a check that shape checking is live."""

import jaxtyping
import pytest
import torch

from cs238_robotaxis.units import mph_to_metres_per_second


def test_mph_to_metres_per_second_known_values() -> None:
    # 25 mph is California's default limit in business and residence
    # districts; 35 mph is the tunnel speed. 1 mph = 0.44704 m/s exactly.
    speeds_mph = torch.tensor([0.0, 25.0, 35.0], dtype=torch.float64)
    expected = torch.tensor([0.0, 11.176, 15.6464], dtype=torch.float64)
    torch.testing.assert_close(mph_to_metres_per_second(speeds_mph), expected)


def test_shape_annotations_are_enforced_under_pytest() -> None:
    # The function takes one speed per segment (a 1-D tensor). A 2-D tensor
    # must be rejected, which shows the jaxtyping + beartype hook configured
    # in pyproject.toml is active, not merely declared.
    two_dimensional = torch.zeros((3, 2))
    with pytest.raises(jaxtyping.TypeCheckError):
        mph_to_metres_per_second(two_dimensional)


def test_dtype_annotations_are_enforced_under_pytest() -> None:
    integer_speeds = torch.tensor([25, 35])
    with pytest.raises(jaxtyping.TypeCheckError):
        mph_to_metres_per_second(integer_speeds)
