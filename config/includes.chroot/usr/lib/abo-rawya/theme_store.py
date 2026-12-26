import json,os,tempfile,time
from pathlib import Path
from themes import Theme,PRESETS
from preferences import config_path
MAX_BYTES=16384
def read_theme(path):
    with Path(path).open("rb") as f:data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError("Theme file too large")
    return Theme.from_dict(json.loads(data.decode("utf-8")))
def write_theme(path,theme):
    if not isinstance(theme,Theme):raise ValueError("Invalid theme")
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".theme-",dir=p.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(theme.to_dict(),f,ensure_ascii=False,indent=2)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def theme_dir():
    return config_path().parent/"themes"
def archive_theme(path):
    """Keep the previous version instead of deleting it.

    The owner's rule: nothing is deleted on an update, old versions go to
    `old`. A replaced theme is moved there with a timestamp so it can be
    restored by hand.
    """
    path=Path(path)
    old=path.parent/"old"
    old.mkdir(parents=True,exist_ok=True)
    stamp=time.strftime("%Y%m%d-%H%M%S")
    target=old/(path.stem+"-"+stamp+path.suffix)
    counter=1
    while target.exists():
        target=old/(path.stem+"-"+stamp+"-"+str(counter)+path.suffix)
        counter+=1
    os.replace(path,target)
    return target


def install_theme(theme,directory=None,replace=False):
    if theme.id in PRESETS:raise ValueError("Cannot replace built-in theme")
    path=Path(directory or theme_dir())/(theme.id+".json")
    if path.exists() and not replace:raise FileExistsError('Theme ID already exists')
    if path.exists():archive_theme(path)
    write_theme(path,theme);return path
def all_themes(directory=None):
    result=dict(PRESETS)
    for p in sorted(Path(directory or theme_dir()).glob("*.json")):
        try:
            t=read_theme(p)
            if t.id==p.stem and t.id not in PRESETS:result[t.id]=t
        except (OSError,ValueError):continue
    return result
