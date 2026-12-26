"""Continuous life for the companion: breath, sway, lean and a step bob.

Every value here is small on purpose. The character should look alive while it
stands still, not like it is being animated at the user.
"""
import math


def _wander(t, seed=0.0):
    return math.sin(t * 0.9 + seed) * 0.6 + math.sin(t * 2.3 + seed * 1.7) * 0.4


def pose(t, walking=False, sleeping=False, alert=False):
    """Return (lean_degrees, scale_x, scale_y, dx, dy) pivoting on the feet."""
    breath = math.sin(t * 1.9)
    sway = _wander(t * 0.7, 1.3)
    lean = sway * 2.6
    dx = sway * 1.8
    dy = 0.0
    sy = 1 + breath * 0.020
    sx = 1 - breath * 0.013
    if walking:
        step = abs(math.sin(t * 7.0))
        dy = -step * 4.2
        sy = 1 + step * 0.022
        sx = 1 - step * 0.014
        lean += math.sin(t * 3.5) * 3.0
    if sleeping:
        sy = 1 + math.sin(t * 0.9) * 0.022
        sx = 1 - math.sin(t * 0.9) * 0.012
        lean *= 0.5
        dx *= 0.5
    if alert:
        lean += math.sin(t * 5.0) * 1.2
        sy += 0.008
    return lean, sx, sy, dx, dy
