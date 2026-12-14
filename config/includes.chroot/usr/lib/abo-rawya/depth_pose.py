from math import isfinite
def depth_pose(dx,dy,near,reduced=False):
    if not all(isfinite(v) for v in (dx,dy)):raise ValueError("Invalid direction")
    if not near or reduced:return 1,0,0
    return 1.12,max(-1,min(1,dx))*2,-3+max(-1,min(1,dy))*1.5
