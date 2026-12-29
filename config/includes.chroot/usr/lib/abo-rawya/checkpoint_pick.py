"""Which checkpoint to restore from, and why the others were left alone.

After a crash or a failed update the owner has a list of checkpoints and has to pick
one. This module picks: the newest checkpoint that was verified, and nothing else.
Every checkpoint it did not pick comes back with a reason, so the choice is not a
guess the owner has to trust.

Four rules:

* Verified only. A checkpoint whose manifest was not checked is not a candidate,
  however new it is.
* A record has to be readable before it can be considered: a name, a timestamp, a
  manifest digest and a size.
* Nothing from the future. A checkpoint dated after now is refused, because a wrong
  clock is a reason to stop, not a reason to restore.
* Nothing is deleted or overwritten here. The module answers with a name and a
  reason; the restore itself is somebody else's job.
"""
import re

HEX = re.compile(r"^[0-9a-f]{64}$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})$")
NO_CANDIDATE = "مفيش checkpoint متحقق منه يصلح للاستعادة، فمفيش حاجة هتترجع من غير قرارك."


def _checkpoint(item):
    if not isinstance(item, dict):
        raise ValueError("a checkpoint is a mapping")
    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a checkpoint has a name")
    created = item.get("created")
    if not isinstance(created, str) or not STAMP.match(created.strip()):
        raise ValueError("a checkpoint carries a timestamp like 2026-12-29T04:00:00Z")
    manifest = item.get("manifest")
    if not isinstance(manifest, str) or not HEX.match(manifest.strip().lower()):
        raise ValueError("a checkpoint carries its manifest digest")
    size = item.get("bytes", 0)
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("a checkpoint size is a whole number")
    return {
        "name": name.strip(),
        "created": created.strip(),
        "manifest": manifest.strip().lower(),
        "bytes": size,
        "verified": item.get("verified") is True,
    }


def _when(stamp):
    """A sortable key from an ISO stamp, without pulling in a date parser."""
    text = stamp.replace("Z", "+00:00")
    date, _, rest = text.partition("T")
    year, month, day = (int(part) for part in date.split("-"))
    clock = rest[:8].replace(":", "")
    offset = 0
    if "+" in rest[8:] or "-" in rest[8:]:
        tail = rest[8:]
        sign = 1 if tail[0] == "+" else -1
        hours, minutes = tail[1:].split(":")
        offset = sign * (int(hours) * 60 + int(minutes))
    return (year, month, day, int(clock), -offset)


def choose(checkpoints, now):
    """The newest verified checkpoint, with a reason for every one left out."""
    if not isinstance(checkpoints, (list, tuple)):
        raise ValueError("checkpoints are a list")
    if not isinstance(now, str) or not STAMP.match(now.strip()):
        raise ValueError("now is a timestamp like 2026-12-29T04:00:00Z")
    limit = _when(now.strip())
    candidates = []
    rejected = []
    seen = set()
    for item in checkpoints:
        try:
            row = _checkpoint(item)
        except ValueError as problem:
            rejected.append({"name": (item or {}).get("name") if isinstance(item, dict) else None,
                             "why": str(problem)})
            continue
        if row["name"] in seen:
            rejected.append({"name": row["name"], "why": "a checkpoint with this name is already listed"})
            continue
        seen.add(row["name"])
        if not row["verified"]:
            rejected.append({"name": row["name"], "why": "its manifest was not verified"})
            continue
        if _when(row["created"]) > limit:
            rejected.append({"name": row["name"], "why": "it is dated after now"})
            continue
        candidates.append(row)
    if not candidates:
        return {"chosen": None, "reason": NO_CANDIDATE, "rejected": rejected, "checked": len(rejected)}
    candidates.sort(key=lambda row: (_when(row["created"]), row["name"]))
    best = candidates[-1]
    for row in candidates[:-1]:
        rejected.append({"name": row["name"], "why": "an older verified checkpoint was available"})
    return {
        "chosen": best["name"],
        "created": best["created"],
        "manifest": best["manifest"],
        "bytes": best["bytes"],
        "reason": "the newest checkpoint whose manifest was verified",
        "rejected": rejected,
        "checked": len(candidates) + len(rejected),
    }
