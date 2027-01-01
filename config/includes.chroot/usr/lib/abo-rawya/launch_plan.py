from dataclasses import dataclass
from pathlib import Path
import hashlib,os,stat,zipfile
@dataclass(frozen=True)
class Plan:
    executable: str
    args: tuple[str,...]
    kind: str
@dataclass(frozen=True)
class Route:
    """Where one program's own runtime state lives. Never created here."""
    engine: str
    prefix: str | None
    reason: str
PREFIX_ENGINES=("wine",)
def route_key(path):
    """Stable identity of a program: its absolute path, not its display name.

    Spelling is normalised first: `.`/`..`, doubled separators and a trailing
    slash all describe one file, so they must give one route. Case is folded by
    `os.path.normcase`, which is a no-op on a case-sensitive filesystem and
    lowercases on a case-insensitive one. That is deliberate: on Linux `a.exe`
    and `A.exe` are two different files and must keep two routes, because
    giving them one prefix is the failure this row exists to prevent; on
    Windows they are one file and must keep one route.
    """
    p=Path(path).absolute()
    if not stat.S_ISREG(p.lstat().st_mode):raise ValueError("Choose a regular file, not a symbolic link")
    return os.path.normcase(os.path.normpath(str(p)))
def route_for(plan,root):
    """Give one program its own prefix under root; native runtimes need none."""
    if not isinstance(plan,Plan):raise ValueError("A route needs a plan")
    base=Path(os.path.normpath(str(Path(root).absolute())))
    if not str(base).strip():raise ValueError("Choose a folder for the routes")
    if plan.executable not in PREFIX_ENGINES:
        return Route(plan.executable,None,"This runtime keeps no per-program prefix; the program file is its own route.")
    target=plan.args[-1] if plan.args else None
    if not isinstance(target,str) or not target:raise ValueError("Plan has no program path to route")
    key=route_key(target)
    slug=Path(key).stem.lower()
    slug="".join(c for c in slug if c.isalnum() or c in "-_") or "program"
    digest=hashlib.sha256(key.encode("utf-8")).hexdigest()[:8]
    prefix=(base/(slug+"-"+digest))
    if base not in prefix.parents:raise ValueError("Route escapes the chosen folder")
    return Route(plan.executable,str(prefix),"One prefix per program; two programs never share one.")
def assert_distinct(routes):
    """Refuse two programs sharing a prefix, or one prefix inside another."""
    seen={}
    for route in routes:
        if not isinstance(route,Route):raise ValueError("Only routes are compared")
        if route.prefix is None:continue
        here=Path(route.prefix)
        for other,owner in seen.items():
            if here==other:raise ValueError("Two programs would share one route: "+str(here))
            if other in here.parents or here in other.parents:
                raise ValueError("One route would sit inside another: "+str(here))
        seen[here]=route
    return True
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
