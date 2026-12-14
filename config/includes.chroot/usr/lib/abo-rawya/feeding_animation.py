"""Time-based feeding choreography, shared by all mascot appearances."""
from dataclasses import dataclass
from math import sin,pi,isfinite

DURATION=3.6

@dataclass(frozen=True)
class Pose:
    phase:str
    sx:float
    sy:float
    mouth:float
    food_x:float
    food_y:float
    food_size:float
    cheeks:float
    paws:float

def sample(elapsed,reduced=False):
    if not isfinite(elapsed):raise ValueError("Invalid animation time")
    t=max(0,min(DURATION,elapsed))
    if reduced:return Pose("static",1,1,.4,48,70,9,0,0)
    if t<.7:
        q=t/.7
        return Pose("reach",1+.07*q,1-.05*q,.15,82-24*q,79-10*q,17,0,q)
    if t<1.4:
        q=(t-.7)/.7
        return Pose("open",1.08,1+.07*q,.2+.8*q,58-10*q,69-13*q,17,0,1)
    if t<1.9:
        q=(t-1.4)/.5
        return Pose("swallow",1.08+.06*sin(pi*q),1.06,1-.6*q,48,56,17*(1-q),.15,1-q)
    if t<3.1:
        q=(t-1.9)/1.2
        chew=(1+sin(q*6*pi))/2
        return Pose("chew",1+.05*chew,1-.04*chew,.13+.22*chew,48,56,0,.8*chew,0)
    q=(t-3.1)/.5
    return Pose("settle",1+.05*(1-q),1,.1,48,56,0,.15*(1-q),0)
