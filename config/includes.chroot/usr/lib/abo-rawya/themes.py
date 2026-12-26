"""Validated visual theme schema, independent of the display server."""
from dataclasses import dataclass, asdict
import re

COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")
ID = re.compile(r"[a-z][a-z0-9-]{0,39}\Z")
LAYOUTS = ("grid", "list", "compact")
DOCKS = ("bottom", "left", "right")
@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    background: str
    surface: str
    accent: str
    text: str
    hover: str
    layout: str
    dock: str
    radius: int
    motion: bool
    def __post_init__(self):
        if not isinstance(self.id,str) or not ID.fullmatch(self.id):
            raise ValueError("Invalid theme ID")
        if not isinstance(self.name,str) or not 1<=len(self.name.strip())<=60:
            raise ValueError("Invalid theme name")
        for color in (self.background,self.surface,self.accent,self.text,self.hover):
            if not isinstance(color,str) or not COLOR.fullmatch(color):
                raise ValueError("Colors must be six-digit RGB hex")
        if self.layout not in LAYOUTS or self.dock not in DOCKS:
            raise ValueError("Unsupported layout or dock")
        if type(self.radius) is not int or not 0<=self.radius<=30:
            raise ValueError("Invalid corner radius")
        if type(self.motion) is not bool:
            raise ValueError("Motion must be boolean")
    def to_dict(self):
        return asdict(self)
    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)!=set(cls.__dataclass_fields__):
            raise ValueError("Unknown or missing theme fields")
        return cls(**data)
    def stylesheet(self):
        return (f"QWidget {{background:{self.background};color:{self.text};font-size:15px;}}"
                f"QPushButton {{background:{self.accent};color:{self.text};border:0;"
                f"border-radius:{self.radius}px;padding:18px;}}"
                f"QPushButton:hover {{background:{self.hover};}}")

AURORA=Theme("aurora","Aurora","#19233f","#20294c","#5147ab","#eff4ff","#5c68bd","grid","bottom",14,True)
PRESETS={
    t.id:t for t in (
        AURORA,
        Theme("paper","Paper","#f4f1e8","#ffffff","#e1d9c5","#202020","#cec3aa","list","left",4,False),
        Theme("arcade","Arcade","#151122","#28203b","#6142a0","#ffffff","#875dc4","compact","right",2,True),
    )
}
def get_theme(theme_id):
    if not isinstance(theme_id,str):
        raise ValueError("Theme ID must be text")
    try:return PRESETS[theme_id]
    except KeyError as exc:raise ValueError("Unknown theme") from exc
