"""A repair log that cannot be quietly edited: one line, one fingerprint.

Every attempt goes in as one line, and every line carries the fingerprint of
the line before it. Change a line in the middle and the chain no longer
matches, so a log that was edited by hand says so instead of looking clean.

Four rules hold:

* Append only: an entry is added with the fingerprint of the current head, and
  the input ledger is never changed in place.
* The fingerprint covers the whole entry, so a changed verdict, action, time or
  detail breaks the chain at that line.
* Verification reports where the chain broke, not just that it did.
* Reading a stored log refuses a malformed line rather than skipping it: a line
  that cannot be read is not a line that was never written.
"""
import hashlib
import json

GENESIS = "0" * 64

BAD_LEDGER = "السجل لازم يكون قاموس."
BAD_ENTRY = "السطر لازم يكون قاموس."
BAD_FIELDS = "السطر محتاج وقت وفعل وحكم."
BAD_LINE = "سطر في السجل مش مقروء: {}"

REQUIRED = ("when", "action", "verdict")

BROKEN_AT = "السلسلة اتكسرت عند السطر {}."
OK = "السلسلة سليمة، {} سطر."


def new_ledger():
    """An empty ledger with its starting fingerprint."""
    return {"head": GENESIS, "entries": []}


def _canonical(entry):
    return json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint(previous, entry):
    """The digest of one line, tied to the line before it."""
    return hashlib.sha256((previous + _canonical(entry)).encode("utf-8")).hexdigest()


def append(ledger, entry):
    """A new ledger with one more line. The input is left alone."""
    if not isinstance(ledger, dict):
        raise ValueError(BAD_LEDGER)
    if not isinstance(entry, dict):
        raise ValueError(BAD_ENTRY)
    for name in REQUIRED:
        if not entry.get(name):
            raise ValueError(BAD_FIELDS)
    clean = {key: entry[key] for key in sorted(entry)}
    previous = ledger.get("head") or GENESIS
    line = dict(clean)
    line["previous"] = previous
    line["digest"] = fingerprint(previous, clean)
    entries = list(ledger.get("entries") or [])
    entries.append(line)
    return {"head": line["digest"], "entries": entries}


def verify(ledger):
    """Is the chain intact, and if not, where does it break?"""
    if not isinstance(ledger, dict):
        raise ValueError(BAD_LEDGER)
    previous = GENESIS
    entries = ledger.get("entries") or []
    for index, line in enumerate(entries, start=1):
        if not isinstance(line, dict):
            return {"ok": False, "broken_at": index, "reason": BROKEN_AT.format(index)}
        body = {key: value for key, value in line.items() if key not in ("previous", "digest")}
        expected = fingerprint(previous, body)
        if line.get("previous") != previous or line.get("digest") != expected:
            return {"ok": False, "broken_at": index, "reason": BROKEN_AT.format(index)}
        previous = line["digest"]
    return {"ok": True, "broken_at": None, "reason": OK.format(len(entries))}


def dump(ledger):
    """The log as text: one json line each."""
    if not isinstance(ledger, dict):
        raise ValueError(BAD_LEDGER)
    return "\n".join(_canonical(line) for line in ledger.get("entries") or [])


def load(text):
    """A ledger back from text, refusing a line that cannot be read."""
    if not isinstance(text, str):
        raise ValueError(BAD_LINE.format(type(text).__name__))
    entries = []
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            raise ValueError(BAD_LINE.format(number))
        if not isinstance(line, dict):
            raise ValueError(BAD_LINE.format(number))
        entries.append(line)
    head = entries[-1].get("digest") if entries else GENESIS
    return {"head": head or GENESIS, "entries": entries}


def last(ledger):
    """The newest line, or nothing when the log is empty."""
    if not isinstance(ledger, dict):
        raise ValueError(BAD_LEDGER)
    entries = ledger.get("entries") or []
    return dict(entries[-1]) if entries else None


def count(ledger):
    """How many attempts the log holds."""
    if not isinstance(ledger, dict):
        raise ValueError(BAD_LEDGER)
    return len(ledger.get("entries") or [])
