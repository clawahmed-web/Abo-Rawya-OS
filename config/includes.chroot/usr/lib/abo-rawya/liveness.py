"""Continuous life for the companion: breath, sway, lean, steps and hops.

Every value is small enough to look like a living character rather than an
animation playing at the user. `mode` names the behaviour the pet is in the
middle of, so each one has its own shape instead of one reused wiggle.
"""
import math


def _wander(t, seed=0.0):
    return math.sin(t * 0.9 + seed) * 0.6 + math.sin(t * 2.3 + seed * 1.7) * 0.4


def pose(t, walking=False, sleeping=False, alert=False, mode=None):
    """Return (lean_degrees, scale_x, scale_y, dx, dy) pivoting on the feet."""
    mode = mode or ("walk" if walking else "idle")
    breath = math.sin(t * 2.1)
    sway = _wander(t * 0.7, 1.3)
    lean = sway * 3.2
    dx = sway * 2.2
    dy = 0.0
    sy = 1 + breath * 0.028
    sx = 1 - breath * 0.018

    if mode == "walk":
        step = abs(math.sin(t * 6.2))
        dy = -step * 6.5
        sy = 1 + step * 0.035
        sx = 1 - step * 0.022
        lean += math.sin(t * 3.1) * 4.5
        dx += math.sin(t * 3.1) * 1.6
    elif mode == "hop":
        phase = (t * 1.6) % 1.0
        air = math.sin(math.pi * phase)
        dy = -air * 14
        sy = 1 + air * 0.10 - (1 - air) * 0.06
        sx = 1 - air * 0.06 + (1 - air) * 0.05
        lean += math.sin(2 * math.pi * phase) * 5
    elif mode == "look":
        glance = math.sin(t * 1.7)
        dx += glance * 5.5
        lean += glance * 6.5
        sy += 0.01
    elif mode == "celebrate":
        wave = math.sin(t * 8.0)
        lean += wave * 7.5
        dx += math.sin(t * 4.0) * 3.0
        dy = -abs(math.sin(t * 4.0)) * 6
        sy += abs(wave) * 0.05
    elif mode == "eat":
        bite = abs(math.sin(t * 5.5))
        sy += bite * 0.03
        lean += math.sin(t * 2.75) * 2.0

    if sleeping:
        sy = 1 + math.sin(t * 0.9) * 0.028
        sx = 1 - math.sin(t * 0.9) * 0.016
        lean *= 0.45
        dx *= 0.45
    if alert:
        lean += math.sin(t * 5.0) * 2.2
        sy += 0.012
    return lean, sx, sy, dx, dy
