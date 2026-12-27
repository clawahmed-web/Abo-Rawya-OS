"""Append-only trail for the actions that change a user's files or consent.

Every entry is one JSON line that carries the SHA-256 digest of the line before
it, so a later review can tell whether the file was edited, reordered or had a
line inserted after the fact. Recording never blocks the action it describes:
a full disk or a read-only home ends in a missing line, never in an exception on
the user's screen.

Known limit: the chain proves the file was not changed *inside* itself. Cutting
entries off the end leaves a shorter but still self-consistent chain, so a
removed tail is only visible by comparing the count with what the caller
recorded earlier. This module claims nothing beyond that, and it never reads,
moves or deletes a user file itself.
"""
import hashlib
import json
import os
import time
from pathlib import Path

GENESIS = "0" * 64
MAX_BYTES = 512 * 1024
MAX_ACTION = 64
MAX_DETAIL_BYTES = 2000
MAX_READ = 5000
_KEYS = {"seq", "at", "action", "details", "prev", "digest"}


def log_path():
    base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state"))
    return base / "abo-rawya" / "audit.log"


def _canonical(entry):
    return json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(entry):
    return hashlib.sha256(_canonical(entry).encode("utf-8")).hexdigest()


def _checked_action(action):
    if type(action) is not str:
        raise ValueError("action must be text")
    name = action.strip()
    if not name or len(name) > MAX_ACTION:
        raise ValueError("action must be 1 to {} characters".format(MAX_ACTION))
    if any(char in name for char in "\r\n\t"):
        raise ValueError("action must stay on one line")
    if not all(char.isprintable() for char in name):
        raise ValueError("action must be printable text")
    return name


def _checked_details(details):
    if any(type(key) is not str or not key for key in details):
        raise ValueError("detail names must be non-empty text")
    try:
        encoded = json.dumps(details, sort_keys=True, allow_nan=False, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("details must be plain JSON values") from exc
    if len(encoded.encode("utf-8")) > MAX_DETAIL_BYTES:
        raise ValueError("details exceed {} bytes".format(MAX_DETAIL_BYTES))
    return json.loads(encoded)


def _tail(path):
    """Return (seq, digest) of the last usable line, or (None, None) if damaged."""
    if not path.exists():
        return 0, GENESIS
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None, None
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return 0, GENESIS
    try:
        last = json.loads(lines[-1])
    except ValueError:
        return None, None
    if not isinstance(last, dict) or set(last) != _KEYS:
        return None, None
    seq = last.get("seq")
    digest = last.get("digest")
    if type(seq) is not int or seq < 1 or type(digest) is not str or len(digest) != 64:
        return None, None
    return seq, digest


def record(action, **details):
    """Append one chained entry. Returns True when it was written."""
    name = _checked_action(action)
    payload = _checked_details(details)
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        seq, prev = _tail(path)
        if seq is None:
            return False
        if path.exists() and path.stat().st_size > MAX_BYTES:
            path.replace(path.with_suffix(".log.old"))
        entry = {"seq": seq + 1,
                 "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "action": name, "details": payload, "prev": prev}
        entry["digest"] = _digest(entry)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def read_entries(limit=None):
    """Return the entries that can be read, oldest first; never raises."""
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("limit must be a positive whole number")
    try:
        path = log_path()
        if not path.exists():
            return []
        entries = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    break
                if not isinstance(row, dict):
                    break
                entries.append(row)
                if limit is not None and len(entries) >= min(limit, MAX_READ):
                    break
        return entries
    except OSError:
        return []


def verify(path=None):
    """Check the chain without changing anything; report the first break."""
    target = Path(path) if path is not None else log_path()
    try:
        if not target.exists():
            return {"state": "unknown", "entries": 0, "broken_at": None, "carried": False,
                    "reason": "No audit trail is recorded on this machine yet"}
        text = target.read_text(encoding="utf-8")
    except OSError:
        return {"state": "unknown", "entries": 0, "broken_at": None, "carried": False,
                "reason": "The audit trail cannot be read"}
    rows = [line for line in text.splitlines() if line.strip()]
    if not rows:
        return {"state": "ok", "entries": 0, "broken_at": None, "carried": False,
                "reason": ""}
    carried = False
    previous = GENESIS
    expected = 1
    for index, line in enumerate(rows, start=1):
        try:
            entry = json.loads(line)
        except ValueError:
            return {"state": "broken", "entries": index - 1, "broken_at": index,
                    "carried": carried, "reason": "Entry {} is not readable JSON".format(index)}
        if not isinstance(entry, dict) or set(entry) != _KEYS:
            return {"state": "broken", "entries": index - 1, "broken_at": index,
                    "carried": carried, "reason": "Entry {} has unexpected fields".format(index)}
        if type(entry["prev"]) is not str:
            return {"state": "broken", "entries": index - 1, "broken_at": index,
                    "carried": carried, "reason": "Entry {} has no usable link".format(index)}
        if index == 1 and entry["prev"] != GENESIS:
            carried = _carried_link(target, entry["prev"])
            if not carried:
                return {"state": "broken", "entries": 0, "broken_at": 1, "carried": False,
                        "reason": "The first entry links to a trail that is not beside it"}
            if type(entry["seq"]) is int and entry["seq"] >= 1:
                expected = entry["seq"]
        if index > 1 and entry["prev"] != previous:
            return {"state": "broken", "entries": index - 1, "broken_at": index,
                    "carried": carried, "reason": "Entry {} does not link to the entry before it".format(index)}
        if type(entry["seq"]) is not int or entry["seq"] != expected:
            return {"state": "broken", "entries": index - 1, "broken_at": index,
                    "carried": carried, "reason": "Entry {} has an unexpected sequence number".format(index)}
        body = {key: entry[key] for key in ("seq", "at", "action", "details", "prev")}
        if entry["digest"] != _digest(body):
            return {"state": "broken", "entries": index - 1, "broken_at": index,
                    "carried": carried, "reason": "Entry {} was changed after it was written".format(index)}
        previous = entry["digest"]
        expected = entry["seq"] + 1
    return {"state": "ok", "entries": len(rows), "broken_at": None, "carried": carried,
            "reason": ""}


def _carried_link(path, prev):
    """A rotated trail may start from the digest of the file it replaced."""
    rotated = path.with_suffix(".log.old")
    try:
        if not rotated.exists():
            return False
        lines = [line for line in rotated.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not lines:
            return False
        last = json.loads(lines[-1])
    except (OSError, ValueError):
        return False
    return isinstance(last, dict) and last.get("digest") == prev


def describe_audit_log(result):
    """Return one short English sentence describing a verification result."""
    if not isinstance(result, dict):
        raise ValueError("result must be a mapping")
    state = result.get("state")
    if state == "unknown":
        reason = result.get("reason") or "unknown reason"
        return "Audit trail unavailable: {}.".format(reason)
    if state == "broken":
        reason = result.get("reason") or "the chain does not verify"
        return "Audit trail does not verify after {} entry(s): {}.".format(
            result.get("entries", 0), reason)
    if state != "ok":
        raise ValueError("result state is not recognised")
    entries = result.get("entries", 0)
    if not entries:
        return "The audit trail is empty."
    carried = " starting from the trail it replaced" if result.get("carried") else ""
    return "Audit trail verifies: {} entry(s){}, chain intact.".format(entries, carried)
