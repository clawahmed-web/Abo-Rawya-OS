"""Inspect APK structure only; not signature verification or execution."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import zipfile
from launch_plan import inspect_file
MAX_ENTRIES=20000
MAX_TOTAL=8*1024**3
@dataclass(frozen=True)
class ApkReview:
    entries:int
    bytes:int
    dex:int
    architectures:tuple[str,...]

def archive_entries(z):
    entries=z.infolist()
    if len(entries)>MAX_ENTRIES:raise ValueError("Too many archive entries")
    seen=set()
    total=0
    for entry in entries:
        name=entry.filename
        p=PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name or not name:raise ValueError("Unsafe archive entry")
        canonical=str(p)
        if canonical in seen:raise ValueError("Duplicate archive entry")
        seen.add(canonical)
        if (entry.external_attr>>16)&0o170000==0o120000:raise ValueError("Archive symlink rejected")
        if entry.flag_bits&1:raise ValueError("Encrypted archive rejected")
        total+=entry.file_size
        if total>MAX_TOTAL:raise ValueError("Archive exceeds size limit")
    return entries,total

def review_apk(path):
    p,_=inspect_file(path)
    if p.suffix.lower()!=".apk":raise ValueError("Choose an APK")
    try:
        with zipfile.ZipFile(p) as z:
            entries,total=archive_entries(z)
            files={e.filename for e in entries if not e.is_dir()}
            if "AndroidManifest.xml" not in files:raise ValueError("Android manifest missing")
            dex=sum(n.startswith("classes") and n.endswith(".dex") and "/" not in n for n in files)
            arches=tuple(sorted({n.split("/")[1] for n in files if n.startswith("lib/") and len(n.split("/"))==3 and n.endswith(".so")}))
            return ApkReview(len(entries),total,dex,arches)
    except zipfile.BadZipFile as exc:raise ValueError("Invalid APK archive") from exc

def describe_apk(review):
    return f"APK structure: {review.entries} entries; {review.bytes} uncompressed bytes; {review.dex} DEX files; native ABI: "+(", ".join(review.architectures) or "none listed")+"; signature not verified"

@dataclass(frozen=True)
class BundleReview:
    apks:tuple[str,...]
    obbs:tuple[str,...]
    bytes:int
def review_xapk(path):
    p,_=inspect_file(path)
    if p.suffix.lower()!=".xapk":raise ValueError("Choose an XAPK")
    try:
        with zipfile.ZipFile(p) as z:
            entries,total=archive_entries(z)
            apks=tuple(e.filename for e in entries if not e.is_dir() and e.filename.lower().endswith(".apk"))
            obbs=tuple(e.filename for e in entries if not e.is_dir() and e.filename.lower().endswith(".obb"))
            if not apks:raise ValueError("Bundle has no APK files")
            return BundleReview(apks,obbs,total)
    except zipfile.BadZipFile as exc:raise ValueError("Invalid XAPK archive") from exc
def describe_xapk(review):
    return f"Bundle review: {len(review.apks)} APK(s), {len(review.obbs)} OBB(s), {review.bytes} bytes uncompressed. No extraction or installation."
