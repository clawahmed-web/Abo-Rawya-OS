import json,os,tempfile
from copy import deepcopy
from pathlib import Path
from behavior_rules import Behavior
from install_profiles import validate_selection
from favorites import validate_favorites,DEFAULT_FAVORITES
from mascot_catalog import SPECIES, FORMS, DEFAULT_SPECIES, DEFAULT_FORM
DEFAULTS={"mascot_enabled":True,"reduced_motion":False,"mascot_size":96,"mascot_speed":1.0,"bubble_enabled":True,"theme":"aurora","mascot_species":DEFAULT_SPECIES,"mascot_form":DEFAULT_FORM,"home_width":50,"cursor_reactions":True,"auto_sleep":True,"behavior":Behavior().as_dict(),"favorites":list(DEFAULT_FAVORITES),"bubble_opacity":100,"file_manager":"dolphin","file_manager_setup_done":False,"installation_modes":[],"installation_modes_language":"en"}
def config_path():
    return Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))/"abo-rawya"/"preferences.json"
def validate(raw):
    out=deepcopy(DEFAULTS)
    if not isinstance(raw,dict):return out
    for key in ("mascot_enabled","reduced_motion","bubble_enabled","cursor_reactions","auto_sleep","file_manager_setup_done"):
        if type(raw.get(key)) is bool:out[key]=raw[key]
    size=raw.get("mascot_size")
    if type(size) is int and 48<=size<=180:out["mascot_size"]=size
    speed=raw.get("mascot_speed")
    if type(speed) in (float,int) and .2<=speed<=2.0:out["mascot_speed"]=float(speed)
    theme=raw.get("theme")
    if isinstance(theme,str) and 1<=len(theme)<=64 and all(c.isalnum() or c in "-_" for c in theme):out["theme"]=theme
    species=raw.get("mascot_species")
    form=raw.get("mascot_form")
    if isinstance(species,str) and species in SPECIES:out["mascot_species"]=species
    if isinstance(form,str) and form in FORMS:out["mascot_form"]=form
    width=raw.get("home_width")
    if type(width) is int and width in (30,40,50,60,75):out["home_width"]=width
    try:out["behavior"]=Behavior.from_dict(raw.get("behavior")).as_dict()
    except ValueError:pass
    out['favorites']=validate_favorites(raw.get('favorites'))
    opacity=raw.get('bubble_opacity')
    if type(opacity) is int and 35<=opacity<=100:out['bubble_opacity']=opacity
    if raw.get("file_manager") in ("dolphin","nemo"):out["file_manager"]=raw["file_manager"]
    try:out["installation_modes"]=list(validate_selection(raw.get("installation_modes",[])))
    except ValueError:pass
    if raw.get("installation_modes_language") in ("en","ar"):out["installation_modes_language"]=raw["installation_modes_language"]
    return out
def load(path=None):
    path=Path(path or config_path())
    try:return validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError,ValueError):return deepcopy(DEFAULTS)
def save(values,path=None):
    path=Path(path or config_path());path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,tmp=tempfile.mkstemp(prefix=".prefs-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:json.dump(validate(values),stream,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return validate(values)
