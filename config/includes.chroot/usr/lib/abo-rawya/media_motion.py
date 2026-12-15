"""Bounded, species-specific procedural dance poses; no audio capture."""
from math import sin,cos,pi,isfinite
from signature_motion import Pose,PROFILES
def dance_pose(species,t,reduced=False):
    profile=PROFILES.get(species)
    if reduced or profile is None or not isfinite(t):return Pose()
    # Different tempos and amplitudes per species; illustrative, not beat detection.
    u=2*pi*t*(.6+profile.beats*.3)/profile.duration
    sway=sin(u);bounce=(1-cos(2*u))/2
    return Pose(angle=sway*(3+profile.tilt*.5),lift=bounce*(2+profile.lift*.6),scale_y=1-profile.squash*.35*bounce,scale_x=1+profile.squash*.2*bounce)
