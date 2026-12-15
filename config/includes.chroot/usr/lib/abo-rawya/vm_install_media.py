"""Read-only structural ISO9660 inspection, not Windows authentication."""
from pathlib import Path
from dataclasses import dataclass
import stat,os
@dataclass(frozen=True)
class InstallMedia:
    path:Path
    size_bytes:int
    volume_id:str
def inspect_iso(source):
    p=Path(source).expanduser().absolute()
    if p.suffix.lower()!=".iso":raise ValueError("Choose an ISO file")
    if not p.is_file():raise ValueError("Choose a regular local file")
    with p.open("rb") as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size<18*2048:raise ValueError("Invalid ISO image")
        for sector in range(16,80):
            f.seek(sector*2048)
            block=f.read(2048)
            if len(block)!=2048 or block[1:6]!=b"CD001" or block[6]!=1:raise ValueError("ISO9660 descriptor missing or invalid")
            if block[0]==255:break
            if block[0]==1:
                volume=block[40:72].decode("ascii",errors="replace").strip()
                return InstallMedia(p,info.st_size,volume)
    raise ValueError("Primary ISO9660 descriptor missing")
