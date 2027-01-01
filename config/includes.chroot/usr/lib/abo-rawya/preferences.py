import json,os,tempfile,fcntl,time
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from behavior_rules import Behavior
from install_profiles import validate_selection
from profile_lifecycle import FIELDS, read_state, change_state, ProfileStateError
from favorites import validate_favorites,DEFAULT_FAVORITES
from mascot_catalog import SPECIES, FORMS, DEFAULT_SPECIES, DEFAULT_FORM
import language_choice
DEFAULTS={"mascot_enabled":True,"reduced_motion":False,"mascot_size":96,"mascot_speed":1.0,"bubble_enabled":True,"theme":"aurora","mascot_species":DEFAULT_SPECIES,"mascot_form":DEFAULT_FORM,"home_width":50,"cursor_reactions":True,"auto_sleep":True,"behavior":Behavior().as_dict(),"favorites":list(DEFAULT_FAVORITES),"bubble_opacity":100,"file_manager":"dolphin","file_manager_setup_done":False,"installation_modes":[],"installation_modes_language":"en","installation_modes_language_set":False,"profile_revision":0,"profile_history":[],"interface_language":"en","glass_quality":"balanced","max_fps":60,"storage_dir":""}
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
    if type(raw.get("installation_modes_language_set")) is bool:out["installation_modes_language_set"]=raw["installation_modes_language_set"]
    # The language is validated by the module that owns the list, not by a pair
    # written here: a choice the menu offers must survive being saved.
    try:out["interface_language"]=language_choice.base(raw.get("interface_language"))
    except ValueError:pass
    # The shell's own cost knobs. Each value is checked by the module that owns it,
    # so a hand-edited file cannot ask for a blur plan or a frame rate nobody wrote.
    try:
        import glass_budget
        if raw.get("glass_quality") in glass_budget.QUALITIES:out["glass_quality"]=raw["glass_quality"]
    except Exception:pass
    try:
        import repaint_gate
        out["max_fps"]=repaint_gate.checked_fps(raw.get("max_fps",out["max_fps"]))
    except ValueError:pass
    storage=raw.get("storage_dir")
    if isinstance(storage,str) and (storage=="" or len(storage)<=4096):out["storage_dir"]=storage
    try:out.update(read_state(raw))
    except ProfileStateError:pass
    return out
def load(path=None):
    path=Path(path or config_path())
    try:return validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError,ValueError):return deepcopy(DEFAULTS)
@contextmanager
def _locked(path):
    """Cooperating preference writers serialize with a per-file advisory lock."""
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(str(path)+".lock",os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        deadline=time.monotonic()+2.0
        while True:
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                # Another window is saving; wait briefly instead of losing the write.
                if time.monotonic()>=deadline:raise BlockingIOError("Preferences are busy in another window") from None
                time.sleep(.02)
        yield
    finally:
        os.close(fd)

def _read_for_write(path):
    # Unlike tolerant load(), never overwrite an unreadable/corrupt existing file.
    try:
        raw=json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return deepcopy(DEFAULTS)
    except (OSError,ValueError) as error:
        raise ProfileStateError("Cannot safely read preferences") from error
    if not isinstance(raw,dict):
        raise ProfileStateError("Invalid preferences")
    state=read_state(raw)
    result=validate(raw)
    result.update(state)
    return result

def _replace(values,path):
    values=validate(values)
    fd,tmp=tempfile.mkstemp(prefix=".prefs-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(values,stream,ensure_ascii=False,indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return values

def save(values,path=None):
    """Save general preferences; profile lifecycle fields use the dedicated commit."""
    path=Path(path or config_path())
    with _locked(path):
        try:current=_read_for_write(path)
        except ProfileStateError as error:raise OSError("Cannot safely save preferences") from error
        merged=dict(current);merged.update(values)
        latest=validate(merged)
        for key in FIELDS:
            latest[key]=deepcopy(current[key])
        return _replace(latest,path)

def commit_profile_change(expected_revision,expected_modes,target,language,*,restore=False,path=None):
    """Atomic locked profile preference transaction; no package-manager operations."""
    path=Path(path or config_path())
    with _locked(path):
        current=_read_for_write(path)
        current.update(change_state(current,expected_revision,expected_modes,target,language,restore=restore))
        return _replace(current,path)
