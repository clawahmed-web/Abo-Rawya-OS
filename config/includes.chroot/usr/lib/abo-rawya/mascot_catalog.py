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
    Species("white_tiger","White tiger","نمر أبيض","#dfe3ee","#3a3f52"),
    Species("husky","Husky","هاسكي","#8f9bb3","#dfe9f5"),
    Species("turtle","Turtle","سلحفاة","#58b99b","#dbef9b"),
    Species("bat","Bat","خفاش","#6b6f9e","#c9b6f2"),
    Species("white_cat","White cat","قط أبيض","#eef1f8","#a9b7e8"),
)})
FORMS=MappingProxyType({f.id:f for f in (
    Form("normal","Normal","عادي","Everyday companion","رفيق يومي"),
    Form("android","Android","أندرويد","Robotic appearance","شكل روبوت"),
    Form("incognito","Incognito","تصفح خفي","Private mode, muted colours","وضع خاص بألوان هادية"),
    Form("gaming","Gaming","ألعاب","Gaming appearance","شكل ألعاب"),
    Form("movie","Movie","فيلم","Watching together","رفيق المشاهدة"),
    Form("music","Music","موسيقى","Dances beside the music","بيرقص جنب الموسيقى"),
    Form("coding","Coding","برمجة","Developer companion appearance","رفيق المبرمج"),
    Form("reading","Reading","قراءة","Sits with an open book","يقعد مع كتاب"),
    Form("sleep","Sleep","نوم","Resting appearance","شكل وهو نايم"),
    Form("security","Security","حماية","Security watch","مراقبة وحماية"),
    Form("charging","Charging","شحن","Charging pose","وضع الشحن"),
    Form("work","Work","عمل","Focus at the desk","شغل على المكتب"),
    Form("streaming","Streaming","بث","On-air companion","رفيق البث"),
    Form("night","Night","ليل","Night colours","ألوان الليل"),
    Form("focus","Focus","تركيز","Quiet focus","تركيز هادي"),
    Form("download","Download","تنزيل","Waiting on a download","مستني تنزيل"),
    Form("update","Update","تحديث","Update in progress","وقت التحديث"),
    Form("meeting","Meeting","اجتماع","Joins the call","معاك في الاجتماع"),
    Form("windows","Windows","ويندوز","Windows companion","رفيق ويندوز"),
    Form("offline","Offline","بدون إنترنت","Offline look","شكل من غير نت"),
    Form("celebration","Celebration","احتفال","Celebration pose","وضع الاحتفال"),
    Form("accessibility","Accessibility","وصول شامل","Accessibility support","دعم إمكانية الوصول"),
)})
DEFAULT_SPECIES="white_cat"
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
