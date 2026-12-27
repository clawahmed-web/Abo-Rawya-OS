"""Say what a restore actually left on disk, file by file, with its SHA-256.

A restore can be interrupted: the machine loses power, an update fails, or the
process is killed half way. Afterwards the owner needs a plain answer to one
question — which files are complete, which never arrived, and which arrived
wrong — before anything is retried or trusted.

`verify_restored` reads the snapshot's own manifest and the target directory and
reports one of four states per file: `complete`, `missing` or `mismatched`. It
writes nothing, deletes nothing and never follows a symbolic link.

Retrying is not hidden here: the caller gets the pending paths back and re-runs
the same verified plan, which is idempotent.
"""
import hashlib
from pathlib import Path

import file_restore

_CHUNK = 64 * 1024
_MAX_FILE_BYTES = 64 * 1024 * 1024


def _hash_file(path):
    """Hash one restored file, bounded, without following anything but the file itself."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while True:
            block = handle.read(_CHUNK)
            if not block:
                break
            size += len(block)
            if size > _MAX_FILE_BYTES:
                raise ValueError("a restored file exceeds the size limit")
            digest.update(block)
    return digest.hexdigest()


def verify_restored(snapshot_dir, target_root):
    """Compare a target directory with the snapshot manifest; write nothing."""
    root = Path(target_root)
    if not root.is_absolute():
        raise ValueError("the target root must be absolute")
    try:
        entries = file_restore.read_manifest(snapshot_dir)
    except file_restore.RestoreError as exc:
        return {"state": "blocked", "files": [], "counts": _counts([]),
                "pending": [], "reason": str(exc)}
    if not root.exists():
        files = [{"path": item["path"], "state": "missing",
                  "expected_sha256": item["sha256"], "actual_sha256": None}
                 for item in entries]
        return {"state": "empty", "files": files, "counts": _counts(files),
                "pending": [item["path"] for item in files], "reason": ""}
    if root.is_symlink() or not root.is_dir():
        return {"state": "blocked", "files": [], "counts": _counts([]),
                "pending": [], "reason": "the target root is not a plain directory"}
    files = []
    for entry in entries:
        destination = root / entry["path"]
        actual = None
        if destination.is_symlink():
            state = "mismatched"
        elif not destination.exists():
            state = "missing"
        elif not destination.is_file():
            state = "mismatched"
        else:
            try:
                actual = _hash_file(destination)
            except (OSError, ValueError):
                state = "mismatched"
            else:
                state = "complete" if actual == entry["sha256"] else "mismatched"
        files.append({"path": entry["path"], "state": state,
                      "expected_sha256": entry["sha256"], "actual_sha256": actual})
    counts = _counts(files)
    pending = [item["path"] for item in files if item["state"] != "complete"]
    if not pending:
        state = "complete"
    elif counts["complete"] == 0:
        state = "empty" if counts["missing"] == len(files) else "partial"
    else:
        state = "partial"
    return {"state": state, "files": files, "counts": counts, "pending": pending,
            "reason": ""}


def _counts(files):
    counts = {"complete": 0, "missing": 0, "mismatched": 0}
    for item in files:
        counts[item["state"]] += 1
    return counts


def describe_restore_verification(result):
    """Return one short English sentence describing a verification result."""
    if not isinstance(result, dict) or "counts" not in result:
        raise ValueError("result must be a verification result")
    state = result.get("state")
    counts = result["counts"]
    if state == "blocked":
        return "The restore cannot be checked: {}.".format(
            result.get("reason") or "the snapshot did not verify")
    if state == "complete":
        return "Restore verified: all {} file(s) match the snapshot.".format(counts["complete"])
    if state == "empty":
        return "Nothing has been restored yet: {} file(s) are still missing.".format(counts["missing"])
    if state == "partial":
        return ("Restore is incomplete: {} of {} file(s) verified, {} missing, {} wrong.".format(
            counts["complete"], sum(counts.values()), counts["missing"], counts["mismatched"]))
    raise ValueError("result state is not recognised")
