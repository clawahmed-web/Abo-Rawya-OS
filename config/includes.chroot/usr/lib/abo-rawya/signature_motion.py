"""Temporary procedural motion profiles until owner-supplied 3D assets arrive."""
from dataclasses import dataclass
from math import sin,pi,isfinite
from types import MappingProxyType
@dataclass(frozen=True)
class Motion:
    name:str
    duration:float
    tilt:float
    lift:float
    squash:float
    beats:int
PROFILES=MappingProxyType({
    "wolf":Motion("Watchful head tilt",2.4,12,1,.02,1),
    "white_tiger":Motion("Playful pounce",1.8,4,9,.12,1),
    "husky":Motion("Happy shake",2.2,6,6,.08,2),
    "turtle":Motion("Shell tuck",2.8,0,0,.18,1),
    "bat":Motion("Hanging sway",3.0,10,2,.05,1),
    "white_cat":Motion("Gentle stretch",2.6,3,1,.10,1),
})
@dataclass(frozen=True)
class Pose:
    angle:float=0
    lift:float=0
    scale_y:float=1
    scale_x:float=1
def sample(species,t,reduced=False):
    profile=PROFILES.get(species)
    if reduced or profile is None or not isfinite(t) or not 0<t<profile.duration:return Pose()
    u=t/profile.duration
    envelope=sin(pi*u)**2
    wave=sin(2*pi*profile.beats*u)
    if species=="turtle":
        return Pose(scale_y=1-profile.squash*envelope,scale_x=1+profile.squash*.5*envelope)
    if species=="cat":
        return Pose(profile.tilt*wave*envelope,profile.lift*envelope,1+profile.squash*envelope,1-profile.squash*.5*envelope)
    return Pose(profile.tilt*wave*envelope,profile.lift*abs(wave)*envelope,1-profile.squash*envelope,1+profile.squash*.5*envelope)


ARABIC_MOTION={"wolf":"ميل راس حذر","white_tiger":"نطة مرحة","husky":"رجّة مبسوطة","turtle":"تدخّل في القوقعة","bat":"تمايل معلّق","white_cat":"تمدّد لطيف"}


def motion_name(species,language="en"):
    profile=PROFILES.get(species)
    if profile is None:return ""
    return ARABIC_MOTION.get(species,profile.name) if language=="ar" else profile.name
