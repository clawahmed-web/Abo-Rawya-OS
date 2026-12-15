"""Pure event arbitration; media discovery and asset playback are separate integrations."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Activity:
    private:bool=False
    gaming:bool=False
    video:bool=False
    music:bool=False
    reduced_motion:bool=False
    paused:bool=False
@dataclass(frozen=True)
class Reaction:
    mode:str
    action:str
    animated:bool
    read_content:bool=False
def decide(activity):
    if activity.private:return Reaction("incognito","rest",False)
    if activity.gaming:return Reaction("gaming","rest",False)
    if activity.paused:return Reaction("normal","rest",False)
    if activity.video:return Reaction("movie","sit",not activity.reduced_motion)
    if activity.music:return Reaction("music","dance" if not activity.reduced_motion else "rest",not activity.reduced_motion)
    return Reaction("normal","idle",not activity.reduced_motion)
