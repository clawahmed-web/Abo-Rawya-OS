import json,os,shutil,stat,tempfile,time
from pathlib import Path
from themes import Theme,PRESETS
from preferences import _locked,config_path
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
    """Copy the old version to an unused name without moving the active file."""
    path = Path(path)
    old = path.parent / "old"
    old.mkdir(exist_ok=True, mode=0o700)
    if old.is_symlink():
        raise ValueError("Theme archive must be a regular directory")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    fd, temporary = tempfile.mkstemp(prefix=".theme-archive-", dir=old)
    try:
        with os.fdopen(fd, "wb") as archive, path.open("rb") as source:
            shutil.copyfileobj(source, archive)
            archive.flush()
            os.fsync(archive.fileno())
        counter = 0
        while True:
            suffix = "" if counter == 0 else f"-{counter}"
            target = old / f"{path.stem}-{stamp}{suffix}{path.suffix}"
            try:
                os.link(temporary, target)
            except FileExistsError:
                counter += 1
            else:
                return target
    finally:
        os.unlink(temporary)


def install_theme(theme, directory=None, replace=False):
    if not isinstance(theme, Theme):
        raise ValueError("Invalid theme")
    if theme.id in PRESETS:
        raise ValueError("Cannot replace built-in theme")
    path = Path(directory or theme_dir()) / (theme.id + ".json")
    with _locked(path):
        try:
            existing = path.lstat()
        except FileNotFoundError:
            pass
        else:
            if not replace:
                raise FileExistsError("Theme ID already exists")
            if not stat.S_ISREG(existing.st_mode):
                raise ValueError("Existing theme must be a regular file")
            archive_theme(path)
        write_theme(path, theme)
    return path


def all_themes(directory=None):
    result=dict(PRESETS)
    for p in sorted(Path(directory or theme_dir()).glob("*.json")):
        try:
            t=read_theme(p)
            if t.id==p.stem and t.id not in PRESETS:result[t.id]=t
        except (OSError,ValueError):continue
    return result
