"""Local cursor-inactivity sleep timer; no keyboard monitoring."""
from dataclasses import dataclass
from math import isfinite
@dataclass
class Rest:
    threshold:float=120.0
    idle:float=0.0
    sleeping:bool=False
    last:tuple|None=None
    def update(self,dt,pos,busy=False,enabled=True):
        if not isfinite(dt) or dt<0:raise ValueError("Invalid elapsed time")
        moved=self.last is not None and pos!=self.last
        self.last=pos
        if busy or not enabled or moved:
            self.idle=0;self.sleeping=False
        else:
            self.idle+=min(dt,1.0)
            if self.idle>=self.threshold:self.sleeping=True
        return self.sleeping
    def sleep(self):
        self.sleeping=True;self.idle=self.threshold
    def wake(self):
        self.sleeping=False;self.idle=0
