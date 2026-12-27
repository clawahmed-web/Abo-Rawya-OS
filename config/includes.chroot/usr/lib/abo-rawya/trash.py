"""User-owned reversible quarantine; never permanently delete user files."""
import json, os, stat, uuid
from pathlib import Path

import audit_log


def _record(action, **details):
    """Note the action in the audit trail; a missing trail never blocks it."""
    try:
        return audit_log.record(action, **details)
    except (OSError, ValueError):
        return False


def default_root():
    return Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share"))/"abo-rawya"/"mascot-trash"

class MascotTrash:
    def __init__(self,root=None):
        self.root=Path(root or default_root()).absolute()
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        if self.root.is_symlink() or not self.root.is_dir(): raise ValueError("Unsafe trash directory")
    def move(self,path):
        source=Path(path).absolute()
        info=source.lstat()
        if not stat.S_ISREG(info.st_mode): raise ValueError("Only regular files can be moved")
        if self.root==source or self.root in source.parents: raise ValueError("File already in trash")
        if info.st_dev!=self.root.stat().st_dev: raise ValueError("Different filesystem: use the system trash instead")
        token=uuid.uuid4().hex
        folder=self.root/token; folder.mkdir(mode=0o700)
        meta=folder/"metadata.json"; target=folder/"payload"
        try:
            meta.write_text(json.dumps({"original":str(source)},ensure_ascii=False),encoding="utf-8")
            os.rename(source,target)
        except BaseException:
            if not target.exists():
                meta.unlink(missing_ok=True); folder.rmdir()
            raise
        _record("file moved to trash", path=str(source), token=token)
        return token
    def restore(self,token):
        if len(token)!=32 or any(c not in "0123456789abcdef" for c in token): raise ValueError("Invalid trash token")
        folder=self.root/token
        if folder.is_symlink(): raise ValueError("Unsafe trash item")
        meta=folder/"metadata.json"; payload=folder/"payload"
        original=Path(json.loads(meta.read_text(encoding="utf-8"))["original"])
        if not original.is_absolute() or not original.parent.is_dir(): raise ValueError("Original folder missing")
        if not stat.S_ISREG(payload.lstat().st_mode): raise ValueError("Invalid payload")
        # Hard-link creation fails if destination exists: never overwrite it.
        os.link(payload,original,follow_symlinks=False)
        payload.unlink(); meta.unlink(); folder.rmdir()
        _record("file restored from trash", path=str(original), token=token)
        return original
    def entries(self):
        out=[]
        for folder in self.root.iterdir():
            if folder.is_symlink() or not folder.is_dir() or not (folder/"payload").is_file(): continue
            try: out.append((folder.name,json.loads((folder/"metadata.json").read_text())["original"]))
            except (OSError,ValueError,KeyError): continue
        return sorted(out)
