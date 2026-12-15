"""Store user-selected PNG or JPEG reference sheets, not executable models or animation assets."""
import os,tempfile
from pathlib import Path
from PyQt6.QtGui import QImageReader
from mascot_catalog import MascotSelection
MAX_FILE=24*1024*1024
MAX_PIXELS=24_000_000
def reference_path(selection,root=None):
    if not isinstance(selection,MascotSelection):raise ValueError("Invalid mascot selection")
    base=Path(root) if root is not None else Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"abo-rawya"/"references"
    return base/selection.species/(selection.form+".png")
def import_reference(selection,source,root=None,replace=False):
    if type(replace) is not bool:raise ValueError('Invalid replacement flag')
    p=Path(source)
    if not p.is_file() or p.stat().st_size>MAX_FILE:raise ValueError("Choose a local PNG or JPEG below 24 MiB")
    reader=QImageReader(str(p))
    reader.setDecideFormatFromContent(True)
    size=reader.size()
    if not size.isValid() or size.width()*size.height()>MAX_PIXELS:raise ValueError("Invalid or oversized reference image")
    if bytes(reader.format()).lower() not in (b"png",b"jpeg",b"jpg"):raise ValueError("Only PNG and JPEG references are supported")
    image=reader.read()
    if image.isNull():raise ValueError("Cannot decode reference image")
    target=reference_path(selection,root)
    target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,name=tempfile.mkstemp(prefix=".reference-",suffix=".png",dir=target.parent)
    os.close(fd)
    try:
        if not image.save(name,"PNG"):raise OSError("Cannot save reference")
        # Atomic no-overwrite: an explicit future replacement action is required.
        if replace:os.replace(name,target)
        else:os.link(name,target)
    finally:
        if os.path.exists(name):os.unlink(name)
    return target
