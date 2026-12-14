from dataclasses import dataclass
from pathlib import Path
import stat,zipfile
@dataclass(frozen=True)
class Plan:
    executable: str
    args: tuple[str,...]
    kind: str
def inspect_file(path):
    p=Path(path).absolute()
    if not stat.S_ISREG(p.lstat().st_mode):raise ValueError("Choose a regular file, not a symbolic link")
    with p.open("rb") as stream: header=stream.read(8)
    return p,header
def plan(path):
    p,header=inspect_file(path);suffix=p.suffix.lower()
    if suffix==".exe" and header.startswith(b"MZ"):return Plan("wine",(str(p),),"Windows executable")
    if suffix==".msi" and header==bytes.fromhex("d0cf11e0a1b11ae1"):return Plan("wine",("msiexec","/i",str(p)),"Windows installer")
    if suffix==".jar" and zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as archive:
            if "META-INF/MANIFEST.MF" not in archive.namelist():raise ValueError("JAR has no manifest")
        return Plan("java",("-jar",str(p)),"Java application")
    if suffix==".appimage" and header.startswith(b"\x7fELF") and header[8:]==b"": 
        with p.open("rb") as stream:signature=stream.read(12)
        if signature[8:10]==b"AI" and signature[10] in (1,2) and p.stat().st_mode&stat.S_IXUSR:return Plan(str(p),(),"AppImage")
    raise ValueError("Unsupported or invalid executable format; no launch")
