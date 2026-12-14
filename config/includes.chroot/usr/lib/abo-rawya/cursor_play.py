"""Time-bounded playful cursor interaction. Never modifies pointer coordinates."""
from dataclasses import dataclass
from math import hypot,isfinite

@dataclass
class CursorPlay:
    mode:str="idle"
    elapsed:float=0
    cooldown:float=0
    next_mode:str="flee"
    def reset(self):
        self.mode="idle";self.elapsed=0;self.cooldown=0
    def step(self,dt,x,y,px,py,width,height,size,near,enabled,home=None):
        if not all(isfinite(v) for v in (dt,x,y,px,py,width,height,size)) or min(width,height,size)<=0:
            raise ValueError("Invalid geometry")
        dt=max(0,min(.1,dt))
        mx=max(0,width-size);my=max(0,height-size)
        x=max(0,min(mx,x));y=max(0,min(my,y))
        if not enabled:
            self.reset();return x,y,False
        self.cooldown=max(0,self.cooldown-dt)
        if self.mode=="idle":
            if not near or self.cooldown>0:return x,y,False
            self.mode=self.next_mode
            self.next_mode="chase" if self.mode=="flee" else "flee"
            self.elapsed=0
        self.elapsed+=dt
        if self.mode=="hidden":
            if self.elapsed>=1.3:
                self.mode="idle";self.cooldown=2;self.elapsed=0
                return x,y,False
            return x,y,True
        if self.mode=="flee":
            if home is not None:
                dx,dy=home[0]-x,home[1]-y
            else:
                dx,dy=x+size/2-px,y+size/2-py
            if self.elapsed>=1.5 or (home is not None and hypot(dx,dy)<8):
                self.mode="hidden";self.elapsed=0;return x,y,True
            speed=300
            if hypot(dx,dy)<.1:dx=1;dy=0
        elif self.mode=="chase":
            dx,dy=px-(x+size/2),py-(y+size/2)
            if self.elapsed>=2 or hypot(dx,dy)<size*.7:
                self.mode="grab";self.elapsed=0;return x,y,True
            speed=220
        elif self.mode=="grab":
            if self.elapsed>=.65:
                self.mode="idle";self.cooldown=2;self.elapsed=0
                return x,y,False
            return x,y,True
        distance=hypot(dx,dy)
        if distance:
            travel=min(distance,speed*dt)
            x+=travel*dx/distance;y+=travel*dy/distance
        return max(0,min(mx,x)),max(0,min(my,y)),True
