from dataclasses import dataclass
import math

@dataclass
class MascotState:
    x: float=20
    y: float=20
    vx: float=90
    vy: float=55
    paused: bool=False
    reduced_motion: bool=False
    mood: str="happy"
    def step(self, seconds, width, height, size):
        if not all(math.isfinite(v) for v in (seconds,width,height,size)) or seconds<0 or min(width,height,size)<0:
            raise ValueError("Invalid movement geometry")
        xmax=max(0,width-size); ymax=max(0,height-size)
        self.x=min(xmax,max(0,self.x)); self.y=min(ymax,max(0,self.y))
        if self.paused or self.reduced_motion:
            return self.x,self.y
        dt=min(seconds,0.1)
        self.x+=self.vx*dt; self.y+=self.vy*dt
        if self.x<=0 or self.x>=xmax:
            self.x=min(xmax,max(0,self.x)); self.vx=abs(self.vx) if self.x<=0 else -abs(self.vx)
        if self.y<=0 or self.y>=ymax:
            self.y=min(ymax,max(0,self.y)); self.vy=abs(self.vy) if self.y<=0 else -abs(self.vy)
        return self.x,self.y
    def set_mood(self, mood):
        if mood not in ("happy","reading","sleeping","surprised","busy","eating","restoring"):
            raise ValueError("Unknown mascot mood")
        self.mood=mood
