import numpy as np

from cs238_robotaxis.network.signals import assign_signal_groups


def test_junctions_within_radius_join_the_nearest_signal() -> None:
    junctions = np.array(
        [[0.0, 0.0], [20.0, 0.0], [100.0, 0.0], [130.0, 0.0], [500.0, 0.0]]
    )
    signals = np.array([[5.0, 0.0], [120.0, 0.0], [900.0, 0.0]])
    junction_signal, unmatched = assign_signal_groups(junctions, signals, radius_m=30.0)
    # A divided intersection (two junctions 20 m apart) shares one signal.
    assert junction_signal.tolist() == [0, 0, 1, 1, -1]
    # A signal with no junction in reach is reported, not dropped silently.
    assert unmatched.tolist() == [2]
