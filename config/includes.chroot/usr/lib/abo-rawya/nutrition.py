"""Virtual companion nutrition, independent of files and purchases."""
from dataclasses import dataclass
from math import isfinite

@dataclass
class Nutrition:
    fullness:float=60.0
    basket:int=4
    def advance(self,seconds):
        if not isfinite(seconds) or seconds<0:raise ValueError("Invalid elapsed time")
        self.fullness=max(0,self.fullness-min(seconds,60)*.035)
    def refill(self):
        self.basket=4
    def feed(self):
        if self.basket<=0 or self.fullness>=95:return False
        self.basket-=1;self.fullness=min(100,self.fullness+22)
        return True
    @property
    def label(self):
        return "Hungry" if self.fullness<30 else ("Full" if self.fullness>=85 else "Content")
