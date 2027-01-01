"""What was downloaded, from where, and what was decided about it.

`download_flow` keeps one download. This module keeps the small local record of
them: a bounded list of rows, each one a name, the site it came from, its size, what
the record said, and when. The rules, and they are the whole design:

* Only the site is kept, never the full address. A download link can carry a token
  in its query, and a history that keeps it is a history that leaks it.
* A row needs a name, a site and a time. A row missing any of them is refused rather
  than written with a blank.
* The list is bounded: the newest rows are kept and the oldest fall off, so the file
  cannot grow without end.
* Clearing keeps the newest rows. The owner can empty the record down to a recent
  tail, never to nothing by accident.
* Nothing here writes a file, reads a download or opens anything. It builds and
  trims the rows; the caller decides where they live.
"""
from urllib.parse import urlsplit

import download_flow as flow

LIMIT = 200
KEEP = 20

BAD_SOURCE = "مصدر التحميل لازم يكون رابط http أو https."
BAD_ENTRY = "السطر محتاج اسم ومصدر ووقت."
BAD_LIMIT = "الحد لازم يكون رقم صحيح موجب."
BAD_KEEP = "العدد اللي بيتساب لازم يكون رقم صحيح موجب."
BAD_ROWS = "السجل لازم يكون قائمة سطور."

SCHEMES = ("http", "https")


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(what)
    return value.strip()


def host_of(source):
    """The site a download came from, with the path and the query dropped."""
    cleaned = _text(source, BAD_SOURCE)
    parts = urlsplit(cleaned)
    if parts.scheme not in SCHEMES or not parts.hostname:
        raise ValueError(BAD_SOURCE)
    return parts.hostname.lower()


def entry(record, at):
    """One row for the record, or a refusal when something is missing."""
    if not isinstance(record, dict):
        raise ValueError(BAD_ENTRY)
    name = _text(record.get("name"), BAD_ENTRY)
    host = host_of(record.get("source"))
    when = _text(at, BAD_ENTRY)
    size = record.get("size")
    if size is not None and (isinstance(size, bool) or not isinstance(size, int) or size < 0):
        raise ValueError(BAD_ENTRY)
    return {"at": when, "name": name, "host": host, "size": size,
            "state": record.get("state"), "steps": list(record.get("steps") or ())}


def _rows(rows):
    if not isinstance(rows, (list, tuple)):
        raise ValueError(BAD_ROWS)
    return list(rows)


def append(rows, row, limit=LIMIT):
    """The record with one row added, oldest rows falling off the end."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ValueError(BAD_LIMIT)
    if not isinstance(row, dict) or "name" not in row or "host" not in row:
        raise ValueError(BAD_ENTRY)
    grown = _rows(rows) + [dict(row)]
    if len(grown) > limit:
        grown = grown[-limit:]
    return grown


def summary(rows):
    """How many downloads ended in each state, and the newest row's time."""
    counted = {}
    for row in _rows(rows):
        state = row.get("state") or flow.PENDING
        counted[state] = counted.get(state, 0) + 1
    newest = rows[-1]["at"] if rows else ""
    return {"total": len(rows), "by_state": counted, "newest": newest}


def clearable(rows, keep=KEEP):
    """The rows that may be cleared, leaving the newest ones alone."""
    if isinstance(keep, bool) or not isinstance(keep, int) or keep <= 0:
        raise ValueError(BAD_KEEP)
    held = _rows(rows)
    if len(held) <= keep:
        return []
    return held[:-keep]


def keep_newest(rows, keep=KEEP):
    """The record after clearing, which is the newest rows and nothing else."""
    if isinstance(keep, bool) or not isinstance(keep, int) or keep <= 0:
        raise ValueError(BAD_KEEP)
    held = _rows(rows)
    if len(held) <= keep:
        return held
    return held[-keep:]


def line(row):
    """One Arabic line for the record's panel."""
    if not isinstance(row, dict) or "name" not in row or "host" not in row:
        raise ValueError(BAD_ENTRY)
    return "«{}» من {} — {}".format(row["name"], row["host"], row.get("state") or flow.PENDING)
