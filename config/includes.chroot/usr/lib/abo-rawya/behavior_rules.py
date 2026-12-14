from dataclasses import dataclass
@dataclass(frozen=True)
class Behavior:
    idle_seconds:int=120
    play_mode:str="alternate"
    idle_animation:bool=True
    def __post_init__(self):
        if type(self.idle_seconds) is not int or not 15<=self.idle_seconds<=1800:raise ValueError("Idle delay outside range")
        if self.play_mode not in ("alternate","flee","chase","off"):raise ValueError("Unknown play action")
        if type(self.idle_animation) is not bool:raise ValueError("Invalid animation flag")
    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)!={"idle_seconds","play_mode","idle_animation"}:raise ValueError("Invalid behavior fields")
        return cls(**data)
    def as_dict(self):
        return dict(idle_seconds=self.idle_seconds,play_mode=self.play_mode,idle_animation=self.idle_animation)
