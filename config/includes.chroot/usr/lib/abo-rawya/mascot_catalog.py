"""Shared character identity and form catalog. Behavior is species-independent."""
from dataclasses import dataclass
from types import MappingProxyType

@dataclass(frozen=True)
class Species:
    id: str
    name: str
    arabic: str
    primary: str
    accent: str

@dataclass(frozen=True)
class Form:
    id: str
    name: str
    arabic: str
    purpose: str
    purpose_arabic: str = ""

SPECIES=MappingProxyType({s.id:s for s in (
    Species("wolf","Wolf","ذئب","#8195bd","#c1e9ff"),
    Species("tiger","Tiger","نمر","#f9a543","#fff0c2"),
    Species("turtle","Turtle","سلحفاة","#58b99b","#dbef9b"),
    Species("fox","Fox","ثعلب","#ee8650","#ffe5b1"),
    Species("cat","Cat","قط","#ab9aed","#a5f2ed"),
)})
FORMS=MappingProxyType({f.id:f for f in (
    Form("normal","Normal","عادي","Everyday companion","رفيق يومي"),
    Form("hybrid","Hybrid","متوسط","Light technology accessories","إكسسوارات تقنية خفيفة"),
    Form("android","Android","أندرويد","Robotic appearance","شكل روبوت"),
    Form("gaming","Gaming","ألعاب","Gaming appearance","شكل ألعاب"),
    Form("coding","Coding","برمجة","Developer companion appearance","رفيق المبرمج"),
)})
DEFAULT_SPECIES="cat"
DEFAULT_FORM="normal"
SHARED_ACTIONS=frozenset(("idle","blink","sleep","hide","chase_cursor","feed","read_file","trash_file","restore_file","return_home"))
@dataclass(frozen=True)
class MascotSelection:
    species: str=DEFAULT_SPECIES
    form: str=DEFAULT_FORM
    def __post_init__(self):
        if not isinstance(self.species,str) or self.species not in SPECIES:
            raise ValueError("Unknown mascot species")
        if not isinstance(self.form,str) or self.form not in FORMS:
            raise ValueError("Unknown mascot form")
    @property
    def character(self):
        return SPECIES[self.species]
    @property
    def appearance(self):
        return FORMS[self.form]
    @property
    def intended_actions(self):
        # Planned common behavior contract, not a declaration of completed animations.
        return SHARED_ACTIONS

def selections():
    return tuple(MascotSelection(species,form) for species in SPECIES for form in FORMS)
