"""Shared test data: one triangle with its UVs and normal."""

EXAMPLE_POSITIONS = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 0.0, 1.0)]
EXAMPLE_UVS = [(0.0, 0.0), (0.5, 0.0), (0.0, 0.25)]
EXAMPLE_NORMAL = (0.0, -1.0, 0.0)
NO_FALLBACK = [(0.0, 0.0, 0.0, 1.0)] * 3


def close(a, b):
    """True when two sequences agree within 1e-6, element by element."""
    return all(abs(x - y) < 1e-6 for x, y in zip(a, b))
