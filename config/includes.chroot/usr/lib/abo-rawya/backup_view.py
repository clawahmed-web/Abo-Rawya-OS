"""The backups page: a real file on this machine, its size, its digest, and its verdict.

A backup that cannot be pointed at is not a backup. So this page does one thing
and says three: it writes an archive of the settings directory, it reports where
the file is and how big it is, and it reports the SHA-256 of what was written.

The rules for what a snapshot record must contain belong to `snapshot_verify`, and
the readable time belongs to `activity_log`; both are read back here rather than
answered a second time. This module writes the file and nothing else: it never
deletes a backup, never overwrites one, and never restores anything.
"""
import hashlib
import json
import os
import tarfile
import time
from pathlib import Path

import activity_log
import snapshot_verify

MANIFEST = "manifest.json"
SUFFIX = ".tar.gz"
DEFAULT_LANGUAGE = "en"

LABELS = {
    "en": {
        "title": "Backups",
        "empty": "No backup has been made on this machine yet.",
        "where": "Backups are written to {}.",
        "made": "Last backup",
        "size": "Size",
        "size_value": "{} bytes",
        "digest": "SHA-256",
        "digest_value": "{}",
        "verifies": "The file on disk still matches the record made with it.",
        "missing": "The file this record names is not on disk any more.",
        "changed": "The file changed after it was recorded.",
        "manifest_broken": "The record itself was edited after it was written.",
        "source": "The archive stays on this machine. Nothing is uploaded.",
        "make": "Make a backup now",
        "failed": "The backup could not be written: {}",
    },
    "ar": {
        "title": "النسخ الاحتياطي",
        "empty": "لسه مفيش نسخة اتعملت على الجهاز ده.",
        "where": "النسخ بتتكتب في {}.",
        "made": "آخر نسخة",
        "size": "الحجم",
        "size_value": "{} بايت",
        "digest": "البصمة",
        "digest_value": "{}",
        "verifies": "الملف اللي على القرص لسه مطابق للسجل اللي اتكتب معاه.",
        "missing": "الملف اللي السجل بيسميه مش موجود على القرص خلاص.",
        "changed": "الملف اتغير بعد ما اتسجل.",
        "manifest_broken": "السجل نفسه اتعدّل بعد ما اتكتب.",
        "source": "النسخة بتفضل على الجهاز ده. مفيش حاجة بتترفع.",
        "make": "اعمل نسخة دلوقتي",
        "failed": "النسخة مااتكتبتش: {}",
    },
}


def _value(text, language):
    """A recorded value (a path, a digest) pinned to its own direction in Arabic."""
    return activity_log.isolate(text) if language == "ar" else text


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


def config_dir():
    """The directory the archive covers: this application's own settings."""
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "abo-rawya"


def backup_dir():
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(base) / "abo-rawya" / "backups"


def archive_name(now=None):
    moment = time.localtime(now if now is not None else time.time())
    return "abo-rawya-{}{}".format(time.strftime("%Y%m%d-%H%M%S", moment), SUFFIX)


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _files_in(source):
    found = []
    for path in sorted(source.rglob("*")):
        if path.is_file():
            found.append(path)
    return found


def create(source=None, target=None, name=None, now=None):
    """Write the archive and the record beside it. Never overwrites, never deletes."""
    source = Path(source) if source is not None else config_dir()
    target = Path(target) if target is not None else backup_dir()
    if not source.is_dir():
        raise ValueError("there is nothing to back up at {}".format(source))
    name = name or archive_name(now)
    if not name.endswith(SUFFIX) or "/" in name:
        raise ValueError("a backup is named like abo-rawya-20270102-012000{}".format(SUFFIX))
    target.mkdir(parents=True, exist_ok=True)
    archive = target / name
    if archive.exists():
        # Two backups with one name would make the older one unreachable.
        raise ValueError("a backup called {} is already there".format(name))
    files = _files_in(source)
    with tarfile.open(archive, "w:gz") as bundle:
        for path in files:
            bundle.add(path, arcname=str(path.relative_to(source)))
    size = archive.stat().st_size
    digest = sha256_of(archive)
    created = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now if now is not None else time.time()))
    record = snapshot_verify.record(name, created, {name: {"size": size, "sha256": digest}})
    (target / MANIFEST).write_text(json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
    return {"name": name, "path": str(archive), "bytes": size, "sha256": digest,
            "created": created, "files": len(files), "target": str(target)}


def contents(archive):
    """What is inside a backup archive: one size and one SHA-256 per file.

    A restore cannot be planned from the archive's own digest: the plan is about
    files, so the files are read out of the archive and digested one by one.
    """
    archive = Path(archive)
    found = {}
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            if not member.isfile():
                continue
            handle = bundle.extractfile(member)
            if handle is None:
                continue
            digest = hashlib.sha256()
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
            found[member.name] = {"size": member.size, "sha256": digest.hexdigest()}
    return found


def latest(target=None):
    """Read the record and check it against the file it names. Never repairs."""
    target = Path(target) if target is not None else backup_dir()
    manifest = target / MANIFEST
    try:
        record = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict):
        return None
    actual = {}
    for name in (record.get("entries") or {}):
        path = target / name
        try:
            actual[name] = {"size": path.stat().st_size, "sha256": sha256_of(path)}
        except OSError:
            continue
    try:
        verdict = snapshot_verify.verify(record, actual)
    except ValueError:
        return {"name": record.get("name") or "", "created": record.get("created") or "",
                "bytes": None, "sha256": None, "state": "manifest_broken", "target": str(target)}
    state = "ok"
    if not verdict["manifest_ok"]:
        state = "manifest_broken"
    elif verdict["missing"]:
        state = "missing"
    elif verdict["changed"]:
        state = "changed"
    entry = (record.get("entries") or {}).get(record.get("name")) or {}
    return {"name": record.get("name") or "", "created": record.get("created") or "",
            "bytes": entry.get("size"), "sha256": entry.get("sha256"),
            "state": state, "target": str(target)}


def _verdict_line(state, said):
    if state == "ok":
        return said["verifies"]
    if state == "missing":
        return said["missing"]
    if state == "changed":
        return said["changed"]
    return said["manifest_broken"]


def screen(target=None, language=DEFAULT_LANGUAGE):
    """The page as data: the last backup, its size, its digest, and whether it holds."""
    said = words(language)
    target = Path(target) if target is not None else backup_dir()
    found = latest(target)
    if found is None:
        return {"title": said["title"], "empty": said["empty"],
                "where": said["where"].format(_value(str(target), language)),
                "rows": [], "state": "none", "source": said["source"]}
    # Every row has a name on the leading edge and its reading on the trailing
    # one: a row with no name beside a number is a number nobody can place.
    rows = [{"label": said["made"],
             "value": activity_log.display_time(found["created"], language)}]
    if found["bytes"] is not None:
        rows.append({"label": said["size"], "value": said["size_value"].format(found["bytes"])})
    if found["sha256"]:
        rows.append({"label": said["digest"],
                     "value": said["digest_value"].format(
                         _value(found["sha256"][:32] + "…", language))})
    return {"title": said["title"], "empty": "",
            "where": said["where"].format(_value(str(target), language)),
            "name": found["name"], "path": str(target / found["name"]),
            "bytes": found["bytes"], "sha256": found["sha256"],
            "rows": rows, "state": found["state"],
            "verdict": _verdict_line(found["state"], said),
            "source": said["source"]}
