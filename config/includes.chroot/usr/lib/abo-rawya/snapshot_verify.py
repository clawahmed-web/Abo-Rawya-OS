"""A snapshot is only valid after its contents and its manifest are both checked.

A snapshot record says what was saved and when: every entry carries a size and a
SHA-256. This module checks a record against what is actually on disk, and refuses
to call anything valid on the strength of a name or a date.

Three rules:

* A size or a name proves nothing. An entry without a SHA-256 is not a valid entry,
  so a record with one is not a valid snapshot.
* A manifest is checked too. ``manifest_digest`` covers the record itself, so a
  record edited after the fact no longer matches the digest that was kept with it.
* Nothing is repaired. What is missing, extra or changed comes back as a list for
  the owner to look at; the module never overwrites either side.
"""
import hashlib
import json
import re

HEX = re.compile(r"^[0-9a-f]{64}$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})$")


def _path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a path is text")
    path = value.strip().replace("\\", "/")
    if path.startswith("/"):
        raise ValueError("a snapshot path is relative")
    parts = [part for part in path.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." for part in parts):
        raise ValueError("a snapshot path stays inside the snapshot")
    return "/".join(parts)


def _entry(facts):
    if not isinstance(facts, dict):
        raise ValueError("an entry is a mapping")
    size = facts.get("size")
    digest = facts.get("sha256")
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("a size is a whole number")
    if not isinstance(digest, str) or not HEX.match(digest.strip().lower()):
        raise ValueError("an entry needs a SHA-256")
    return {"size": size, "sha256": digest.strip().lower()}


def _entries(files):
    if not isinstance(files, dict):
        raise ValueError("entries are a mapping of paths")
    return {_path(path): _entry(facts) for path, facts in files.items()}


def record(name, created, files):
    """A snapshot record, with a manifest digest over its own contents."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a snapshot has a name")
    if not isinstance(created, str) or not STAMP.match(created.strip()):
        raise ValueError("a snapshot carries a timestamp like 2026-12-29T04:00:00Z")
    entries = _entries(files)
    if not entries:
        raise ValueError("a snapshot with no entries proves nothing")
    body = {"name": name.strip(), "created": created.strip(), "entries": entries}
    body["manifest"] = manifest_digest(body)
    return body


def manifest_digest(body):
    """A digest over the name, the timestamp and every entry, in a fixed order."""
    if not isinstance(body, dict):
        raise ValueError("a snapshot is a mapping")
    entries = _entries(body.get("entries") or {})
    canonical = json.dumps(
        {
            "name": body.get("name"),
            "created": body.get("created"),
            "entries": [[path, entries[path]["size"], entries[path]["sha256"]] for path in sorted(entries)],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify(body, actual):
    """Check a record against what is really there. Nothing is repaired."""
    if not isinstance(body, dict):
        raise ValueError("a snapshot is a mapping")
    kept = body.get("manifest")
    if not isinstance(kept, str) or not HEX.match(kept.strip().lower()):
        raise ValueError("a snapshot carries its manifest digest")
    entries = _entries(body.get("entries") or {})
    on_disk = _entries(actual)
    missing = sorted(path for path in entries if path not in on_disk)
    extra = sorted(path for path in on_disk if path not in entries)
    changed = sorted(
        path
        for path in entries
        if path in on_disk
        and (entries[path]["size"] != on_disk[path]["size"] or entries[path]["sha256"] != on_disk[path]["sha256"])
    )
    manifest_ok = manifest_digest(body) == kept.strip().lower()
    return {
        "ok": manifest_ok and not missing and not extra and not changed,
        "manifest_ok": manifest_ok,
        "missing": missing,
        "extra": extra,
        "changed": changed,
        "checked": len(entries),
    }
