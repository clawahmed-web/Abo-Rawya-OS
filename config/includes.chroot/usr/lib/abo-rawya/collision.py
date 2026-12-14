from dataclasses import dataclass
@dataclass(frozen=True)
class Icon:
    name: str
    x: float
    y: float
    size: float=64
def overlap(x,y,size,icon):
    return x < icon.x+icon.size and x+size > icon.x and y < icon.y+icon.size and y+size > icon.y
class CollisionTracker:
    def __init__(self): self.touching=set()
    def update(self,x,y,size,icons):
        current={icon.name for icon in icons if overlap(x,y,size,icon)}
        hits=current-self.touching
        self.touching=current
        return hits
