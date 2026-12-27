"""Read-only, bounded inventory of local recovery snapshots.

This module never restores, deletes, mounts, unmounts or writes anything.
It reads one manifest file plus the snapshot directories beside it and
returns plain summaries so a later patch can act on them with the user's
explicit consent.
"""
import json
import os
import re
import time

_MANIFEST_NAME = "manifest.json"
_MAX_MANIFEST_BYTES = 256 * 1024
_MAX_ENTRIES = 256
_MAX_ID = 64
_MAX_LABEL = 120
_SNAPSHOT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _positive_limit(value, label):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError("{} must be a positive integer".format(label))


def _whole_number(value, label):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("{} must be a non-negative integer".format(label))
    return value


def parse_snapshot_manifest(payload, max_bytes=_MAX_MANIFEST_BYTES):
    """Parse a bounded snapshot manifest into validated entries.

    The manifest is a JSON list of objects with an id, a creation time in
    seconds since the epoch and a size in bytes. Anything unexpected is
    rejected rather than guessed at.
    """
    _positive_limit(max_bytes, "max_bytes")
    if not isinstance(payload, (str, bytes)):
        raise ValueError("snapshot manifest must be UTF-8 JSON text")
    try:
        raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        if not raw or len(raw) > max_bytes:
            raise ValueError("snapshot manifest is empty or exceeds the byte limit")
        decoded = raw.decode("utf-8")

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("duplicate JSON object key")
                result[key] = value
            return result

        document = json.loads(decoded, object_pairs_hook=unique_object)
    except (UnicodeEncodeError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("snapshot manifest is not valid bounded UTF-8 JSON") from exc

    if not isinstance(document, list):
        raise ValueError("snapshot manifest must be a list")
    if len(document) > _MAX_ENTRIES:
        raise ValueError("snapshot manifest exceeds the entry limit")

    entries = []
    seen = set()
    for item in document:
        if not isinstance(item, dict):
            raise ValueError("snapshot entry must be an object")
        snapshot_id = item.get("id")
        if not isinstance(snapshot_id, str) or not _SNAPSHOT_ID.match(snapshot_id):
            raise ValueError("snapshot id is missing or not a safe identifier")
        if snapshot_id in seen:
            raise ValueError("snapshot id is duplicated")
        seen.add(snapshot_id)
        created_at = _whole_number(item.get("created_at"), "created_at")
        size_bytes = _whole_number(item.get("size_bytes"), "size_bytes")
        label = item.get("label", "")
        if label is None:
            label = ""
        if not isinstance(label, str) or len(label) > _MAX_LABEL:
            raise ValueError("snapshot label must be text within the length limit")
        entries.append(
            {
                "id": snapshot_id,
                "created_at": created_at,
                "size_bytes": size_bytes,
                "label": label,
            }
        )
    return entries


def _read_manifest(path, max_bytes):
    with open(path, "rb") as handle:
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("snapshot manifest exceeds the byte limit")
    return raw


def collect_recovery_snapshots(root, *, now=None, max_bytes=_MAX_MANIFEST_BYTES, max_entries=_MAX_ENTRIES):
    """Return a read-only summary of the snapshots recorded under root.

    Nothing is opened for writing, created, renamed or removed. A missing or
    unreadable root is reported as unavailable rather than as an empty list.
    """
    _positive_limit(max_bytes, "max_bytes")
    _positive_limit(max_entries, "max_entries")
    current = time.time() if now is None else now
    if not isinstance(current, (int, float)) or isinstance(current, bool):
        raise ValueError("now must be a number of seconds since the epoch")

    if not isinstance(root, str) or not root:
        raise ValueError("root must be a non-empty path")

    summary = {
        "state": "unavailable",
        "reason": "",
        "snapshots": [],
        "total_bytes": 0,
        "missing_directories": [],
    }

    if os.path.islink(root):
        summary["reason"] = "the snapshot root is a symbolic link"
        return summary
    if not os.path.exists(root):
        summary["reason"] = "the snapshot root does not exist"
        return summary
    if not os.path.isdir(root):
        summary["reason"] = "the snapshot root is not a directory"
        return summary

    manifest_path = os.path.join(root, _MANIFEST_NAME)
    if os.path.islink(manifest_path):
        summary["reason"] = "the snapshot manifest is a symbolic link"
        return summary
    if not os.path.isfile(manifest_path):
        summary["reason"] = "there is no snapshot manifest yet"
        return summary

    try:
        entries = parse_snapshot_manifest(_read_manifest(manifest_path, max_bytes), max_bytes=max_bytes)
    except OSError as exc:
        summary["reason"] = "the snapshot manifest could not be read ({})".format(type(exc).__name__)
        return summary
    except ValueError as exc:
        summary["reason"] = str(exc)
        return summary

    if len(entries) > max_entries:
        summary["reason"] = "the snapshot manifest exceeds the entry limit"
        return summary

    snapshots = []
    total = 0
    missing = []
    for entry in entries:
        directory = os.path.join(root, entry["id"])
        present = os.path.isdir(directory) and not os.path.islink(directory)
        if not present:
            missing.append(entry["id"])
        age_seconds = float(current) - float(entry["created_at"])
        snapshots.append(
            {
                "id": entry["id"],
                "label": entry["label"],
                "created_at": entry["created_at"],
                "size_bytes": entry["size_bytes"],
                "age_days": round(age_seconds / 86400.0, 2),
                "directory_present": present,
                "future_timestamp": age_seconds < 0,
            }
        )
        total += entry["size_bytes"]

    snapshots.sort(key=lambda item: (-item["created_at"], item["id"]))
    summary.update(
        {
            "state": "ok",
            "reason": "",
            "snapshots": snapshots,
            "total_bytes": total,
            "missing_directories": missing,
        }
    )
    return summary


def describe_recovery_snapshots(summary):
    """Return one short English sentence describing a collected summary."""
    if not isinstance(summary, dict):
        raise ValueError("summary must be a mapping")
    state = summary.get("state")
    if state == "unavailable":
        reason = summary.get("reason") or "unknown reason"
        return "Recovery snapshots are unavailable: {}.".format(reason)
    if state != "ok":
        raise ValueError("summary state is not recognised")
    snapshots = summary.get("snapshots") or []
    if not snapshots:
        return "No local recovery snapshots are recorded."
    newest = snapshots[0]
    return "{} recovery snapshot(s) recorded; newest {} is {} day(s) old.".format(
        len(snapshots), newest.get("id"), newest.get("age_days")
    )
