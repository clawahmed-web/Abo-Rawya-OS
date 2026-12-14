from math import sin,pi,isfinite
def idle_pose(t,reduced=False,sleeping=False):
    if not isfinite(t):raise ValueError("Invalid time")
    if reduced:return 1.0,sleeping
    blink=sleeping or (t%4.5)>4.32
    return 1+(.018 if sleeping else .028)*sin(t*2*pi/2.8),blink
