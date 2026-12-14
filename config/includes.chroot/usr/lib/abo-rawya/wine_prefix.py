import hashlib,os,re
from pathlib import Path
def prefix_root():
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"abo-rawya"/"wine"
def prefix_for(path,root=None):
    p=Path(path).resolve(strict=True)
    name=re.sub(r"[^a-zA-Z0-9_-]","-",p.stem)[:35] or "app"
    key=hashlib.sha256(os.fsencode(p)).hexdigest()[:16]
    parent=Path(root or prefix_root());parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    dest=parent/(name+"-"+key)
    dest.mkdir(exist_ok=True,mode=0o700)
    if dest.is_symlink() or not dest.is_dir():raise ValueError("Unsafe Wine prefix")
    return dest
