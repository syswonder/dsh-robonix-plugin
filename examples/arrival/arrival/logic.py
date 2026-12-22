from math import hypot


def arrived(x, y, goal_x, goal_y, tolerance) -> bool:
    """Return whether the planar distance in metres is within tolerance."""
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    return hypot(x - goal_x, y - goal_y) <= tolerance
