"""Plan and apply a verified restore of a file set, inside one caller-named root.

The owner's rule for recovery is: check first, confirm explicitly, then write —
and never touch anything outside the place the caller named. This module does
that for a file set described by its own manifest:

1. `plan_restore` reads the snapshot manifest, refuses unsafe entries, and hashes
   every source file. Nothing is written.
2. The plan carries a digest. `apply_restore` runs only when the caller passes
   that exact digest back, so an accidental call cannot restore anything.
3. Before each write the source is hashed again: a file that changed between the
   plan and the apply is refused instead of copied.
4. Writes are atomic (temporary file, then `os.replace`), stay inside the target
   root, and refuse symlinks. Nothing is ever deleted, including files that are
   not part of the restore.

It does not restore a root filesystem, does not touch a block device, and does
not read the recovery snapshot inventory yet; connecting the two is a later patch.
"""
import hashlib
import json
import os
import tempfile
from pathlib import Path

MAX_FILES = 512
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
CHUNK = 64 * 1024


class RestoreError(RuntimeError):
    """A refusal that the caller must show, not retry blindly."""


def _hash_file(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while True:
            block = handle.read(CHUNK)
            if not block:
                break
            size += len(block)
            if size > MAX_FILE_BYTES:
                raise RestoreError("a snapshot file exceeds the size limit")
            digest.update(block)
    return digest.hexdigest(), size


def _safe_relative(name):
    if type(name) is not str or not name or len(name) > 512:
        raise RestoreError("a snapshot entry has no usable path")
    if name.startswith("/") or name.startswith("~"):
        raise RestoreError("a snapshot entry uses an absolute path")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise RestoreError("a snapshot entry escapes its directory")
    if any(part.startswith(".") and part != "." for part in parts[:1]):
        raise RestoreError("a snapshot entry starts with a hidden segment")
    return name


def read_manifest(snapshot_dir):
    """Read and validate the snapshot's file manifest; never writes."""
    directory = Path(snapshot_dir)
    manifest = directory / "files.json"
    try:
        raw = manifest.read_bytes()
    except OSError as exc:
        raise RestoreError("the snapshot manifest cannot be read") from exc
    if len(raw) > 1024 * 1024:
        raise RestoreError("the snapshot manifest is too large")
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise RestoreError("the snapshot manifest is not valid JSON") from exc
    if not isinstance(document, list) or not document:
        raise RestoreError("the snapshot manifest must be a non-empty list")
    if len(document) > MAX_FILES:
        raise RestoreError("the snapshot manifest exceeds the file limit")
    entries = []
    seen = set()
    total = 0
    for item in document:
        if not isinstance(item, dict) or set(item) != {"path", "sha256", "size"}:
            raise RestoreError("a snapshot entry has unexpected fields")
        name = _safe_relative(item["path"])
        digest = item["sha256"]
        size = item["size"]
        if name in seen:
            raise RestoreError("the snapshot manifest repeats a path")
        if type(digest) is not str or len(digest) != 64 or any(
                char not in "0123456789abcdef" for char in digest):
            raise RestoreError("a snapshot entry has an invalid hash")
        if type(size) is not int or isinstance(size, bool) or size < 0 or size > MAX_FILE_BYTES:
            raise RestoreError("a snapshot entry has an invalid size")
        seen.add(name)
        total += size
        if total > MAX_TOTAL_BYTES:
            raise RestoreError("the snapshot exceeds the total size limit")
        entries.append({"path": name, "sha256": digest, "size": size})
    return entries


def _plan_digest(entries):
    canonical = json.dumps(entries, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def plan_restore(snapshot_dir, target_root):
    """Verify the snapshot and describe what a restore would write. Nothing is written."""
    root = Path(target_root)
    if not root.is_absolute():
        raise RestoreError("the target root must be absolute")
    entries = read_manifest(snapshot_dir)
    checked = []
    for entry in entries:
        source = Path(snapshot_dir) / entry["path"]
        if source.is_symlink() or not source.is_file():
            return {"state": "blocked", "executes": False, "files": [],
                    "plan_digest": "",
                    "reasons": ["{} is missing or is not a regular file".format(entry["path"])]}
        digest, size = _hash_file(source)
        if digest != entry["sha256"]:
            return {"state": "blocked", "executes": False, "files": [], "plan_digest": "",
                    "reasons": ["{} does not match the hash in the manifest".format(entry["path"])]}
        if size != entry["size"]:
            return {"state": "blocked", "executes": False, "files": [], "plan_digest": "",
                    "reasons": ["{} is a different size than the manifest records".format(entry["path"])]}
        checked.append(dict(entry))
    return {"state": "ok", "executes": False, "files": checked,
            "plan_digest": _plan_digest(checked), "reasons": []}


def apply_restore(plan, snapshot_dir, target_root, confirm_digest):
    """Write the planned files inside the target root after an explicit confirmation."""
    if not isinstance(plan, dict) or plan.get("state") != "ok":
        raise RestoreError("only a verified plan can be applied")
    if plan.get("executes"):
        raise RestoreError("a plan must never be marked as executed")
    if confirm_digest != plan.get("plan_digest"):
        raise RestoreError("the confirmation does not match this plan")
    files = plan.get("files")
    if not isinstance(files, list) or not files:
        raise RestoreError("the plan holds no files")
    if _plan_digest(files) != confirm_digest:
        raise RestoreError("the plan was changed after it was made")
    root = Path(target_root)
    if not root.is_absolute():
        raise RestoreError("the target root must be absolute")
    # Verify every source before the target root exists at all, so a snapshot that
    # changed after the plan leaves nothing behind, not even an empty directory.
    for entry in files:
        name = _safe_relative(entry["path"])
        source = Path(snapshot_dir) / name
        if source.is_symlink() or not source.is_file():
            raise RestoreError("{} disappeared before it could be restored".format(name))
        if _hash_file(source)[0] != entry["sha256"]:
            raise RestoreError("{} changed after the plan was made".format(name))
    root.mkdir(parents=True, exist_ok=True)
    if root.is_symlink():
        raise RestoreError("the target root must not be a symlink")
    written = []
    for entry in files:
        name = _safe_relative(entry["path"])
        source = Path(snapshot_dir) / name
        if source.is_symlink() or not source.is_file():
            raise RestoreError("{} disappeared before it could be restored".format(name))
        digest, _size = _hash_file(source)
        if digest != entry["sha256"]:
            raise RestoreError("{} changed after the plan was made".format(name))
        destination = root / name
        parent = destination.parent
        parent.mkdir(parents=True, exist_ok=True)
        resolved_root = root.resolve()
        resolved_parent = parent.resolve()
        if parent.is_symlink() or (resolved_parent != resolved_root
                                   and resolved_root not in resolved_parent.parents):
            raise RestoreError("{} would be written outside the target root".format(name))
        if destination.exists() and destination.is_symlink():
            raise RestoreError("{} is a symlink and will not be replaced".format(name))
        handle, temporary = tempfile.mkstemp(dir=str(parent), prefix=".restore-")
        try:
            with os.fdopen(handle, "wb") as target:
                with source.open("rb") as original:
                    while True:
                        block = original.read(CHUNK)
                        if not block:
                            break
                        target.write(block)
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary, destination)
        except BaseException:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
        written.append({"path": name, "sha256": digest})
    return {"state": "ok", "written": written, "count": len(written), "deleted": []}


def describe_restore(result):
    """Return one short English sentence describing a plan or a finished restore."""
    if not isinstance(result, dict):
        raise ValueError("result must be a mapping")
    if "plan_digest" in result:
        if result.get("executes"):
            raise ValueError("a plan must never claim that it executed")
        if result.get("state") == "blocked":
            reasons = result.get("reasons") or []
            return "Restore is blocked: {}.".format("; ".join(reasons) or "the snapshot did not verify")
        files = result.get("files") or []
        return ("Restore plan ready for {} file(s); nothing has been written and the plan needs an "
                "explicit confirmation.".format(len(files)))
    if result.get("state") == "ok":
        return "Restore finished: {} file(s) written and verified; nothing was deleted.".format(
            result.get("count", 0))
    raise ValueError("result is not a plan or a finished restore")
