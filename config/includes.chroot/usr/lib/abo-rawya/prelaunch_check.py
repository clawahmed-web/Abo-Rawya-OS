"""Before a program runs: is it still the same file that was checked?

A file can be reviewed, approved, and then quietly replaced. This module is the last
look before launch: it compares what is on disk now with what was checked, and it
refuses when they differ.

Four rules:

* A different hash is a refusal, not a warning. Size and timestamp can be made to
  look right; the hash cannot.
* A missing file is a refusal too. "It was here a minute ago" is not an answer.
* An old check expires. A scan from last week is not a check of this file now, so
  the answer is "look again", not "go ahead".
* Nothing here reads a disk. The caller hands in what it found, so a test can hand
  in exactly the case it wants to prove.
"""
STALE_AFTER = 24 * 60 * 60
CHANGED = "الملف اتغيّر بعد الفحص، فمش هيتشغّل."
MISSING = "الملف مش موجود دلوقتي، فمفيش حاجة هتتشغّل."
SIZE_CHANGED = "حجم الملف اتغيّر بعد الفحص، فمش هيتشغّل."
STALE = "الفحص قديم، لازم فحص جديد قبل التشغيل."
OK = "الملف هو نفسه اللي اتفحص."


def _hash(value, what):
    if not isinstance(value, str) or len(value.strip()) != 64:
        raise ValueError("{} is a SHA-256".format(what))
    text = value.strip().lower()
    if any(ch not in "0123456789abcdef" for ch in text):
        raise ValueError("{} is a SHA-256".format(what))
    return text


def _record(scan):
    if not isinstance(scan, dict):
        raise ValueError("a scan is a mapping")
    path = scan.get("path")
    if not isinstance(path, str) or not path.strip():
        raise ValueError("a scan has a path")
    size = scan.get("size")
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("a scan size is a whole number")
    at = scan.get("at")
    if isinstance(at, bool) or not isinstance(at, (int, float)) or at < 0:
        raise ValueError("a scan time is a number of seconds")
    return {
        "path": path.strip(),
        "sha256": _hash(scan.get("sha256"), "a scanned hash"),
        "size": size,
        "at": float(at),
    }


def check(scan, found, now, stale_after=STALE_AFTER):
    """Run it, or refuse and say why."""
    record = _record(scan)
    if isinstance(now, bool) or not isinstance(now, (int, float)) or now < 0:
        raise ValueError("now is a number of seconds")
    if isinstance(stale_after, bool) or not isinstance(stale_after, (int, float)) or stale_after <= 0:
        raise ValueError("the age limit is a number of seconds above zero")
    if found is None:
        return {"ok": False, "reason": MISSING, "path": record["path"]}
    if not isinstance(found, dict):
        raise ValueError("what was found is a mapping, or nothing")
    path = found.get("path", record["path"])
    if not isinstance(path, str) or not path.strip():
        raise ValueError("a path is text")
    if now - record["at"] > stale_after:
        return {"ok": False, "reason": STALE, "path": record["path"], "age": now - record["at"]}
    here = _hash(found.get("sha256"), "a found hash")
    if here != record["sha256"]:
        return {"ok": False, "reason": CHANGED, "path": record["path"], "was": record["sha256"], "now": here}
    size = found.get("size")
    if size is not None:
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("a size is a whole number")
        if size != record["size"]:
            return {"ok": False, "reason": SIZE_CHANGED, "path": record["path"], "was": record["size"], "now": size}
    return {"ok": True, "reason": OK, "path": record["path"], "sha256": record["sha256"]}
