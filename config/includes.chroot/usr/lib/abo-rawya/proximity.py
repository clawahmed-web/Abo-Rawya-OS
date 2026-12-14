"""Bounded cursor proximity reaction with hysteresis and no input interception."""
from dataclasses import dataclass
from math import hypot,isfinite

@dataclass
class Proximity:
    near: bool=False
    dx: float=0.0
    dy: float=0.0
    def reset(self):
        self.near=False
        self.dx=self.dy=0.0
    def update(self,cx,cy,px,py,size,enabled=True):
        if not enabled or not all(isfinite(v) for v in (cx,cy,px,py,size)) or size<=0:
            self.reset();return False
        dx,dy=px-cx,py-cy
        distance=hypot(dx,dy)
        limit=max(48.0,size*(1.8 if self.near else 1.25))
        self.near=distance<=limit
        if self.near and distance>0:
            self.dx=dx/distance;self.dy=dy/distance
        else:self.dx=self.dy=0.0
        return self.near
