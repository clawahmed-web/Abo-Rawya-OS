"""What the machine looks like right now, read once and kept honest.

The first half of self-maintenance is knowing what is going on. This module takes
the raw output of the four things worth watching — failed services, a broken
package database, the last boot, and free space — and turns each into a small
fact with a state, or into "unknown" with the reason it could not be read.

Four rules hold:

* A source that could not be read is unknown, never empty. "No failed services"
  and "the service list could not be read" are different answers.
* Every parser is bounded and total: bad input gives unknown with a reason, not
  an exception and not half a list.
* Nothing is decided here. A snapshot says what is; whether it is a fault is the
  detector's job.
* Nothing here runs a command. The caller passes the text it already collected,
  so a test can put in exactly the case it wants to prove.
"""
OK = "ok"
UNKNOWN = "unknown"
STATES = (OK, UNKNOWN)

MAX_BYTES = 512 * 1024

BAD_SOURCES = "اللقطة محتاجة مصادر القراءة."

UNREADABLE = "المصدر ده ماتقريش: {}."
TOO_BIG = "مخرجات المصدر أكبر من الحد."
BAD_TEXT = "مخرجات المصدر لازم تكون نص."


def _text(payload):
    if isinstance(payload, bytes):
        try:
            payload = payload.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError(BAD_TEXT)
    if not isinstance(payload, str):
        raise ValueError(BAD_TEXT)
    if len(payload.encode("utf-8")) > MAX_BYTES:
        raise ValueError(TOO_BIG)
    return payload


def _unknown(reason):
    return {"state": UNKNOWN, "reason": reason, "items": []}


def failed_services(payload):
    """The units the service manager reports as failed."""
    if payload is None:
        return _unknown(UNREADABLE.format("systemctl"))
    text = _text(payload)
    items = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("UNIT") or stripped.startswith("0 loaded"):
            continue
        parts = stripped.split()
        if len(parts) < 2:
            continue
        name = parts[0]
        if not name.endswith((".service", ".socket", ".timer", ".mount")):
            continue
        if len(parts) >= 3 and parts[2] != "failed":
            continue
        if name in [item["name"] for item in items]:
            continue
        items.append({"name": name, "load": parts[1]})
    return {"state": OK, "reason": "", "items": items}


def broken_packages(payload):
    """The packages the package database reports as needing attention."""
    if payload is None:
        return _unknown(UNREADABLE.format("dpkg"))
    text = _text(payload)
    items = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith(("the following packages", "dpkg: ")):
            continue
        name = stripped.split(":")[0].split()[0]
        if not name or name.startswith("("):
            continue
        if name not in items:
            items.append(name)
    return {"state": OK, "reason": "", "items": items}


def last_boot(payload):
    """Whether the last boot finished, when the machine says so."""
    if payload is None:
        return _unknown(UNREADABLE.format("boot"))
    text = _text(payload).strip().lower()
    if not text:
        return _unknown(UNREADABLE.format("boot"))
    words = text.split()
    finished = any(word in ("done", "finished", "ok") for word in words)
    failed = any(word in ("failed", "degraded", "emergency") for word in words)
    if finished and not failed:
        state = "clean"
    elif failed:
        state = "failed"
    else:
        state = "unclear"
    return {"state": OK, "reason": "", "boot": state}


def free_space(payload, minimum_bytes=2 * 1024 ** 3):
    """Free bytes per mount, and which mounts are under the minimum."""
    if payload is None:
        return _unknown(UNREADABLE.format("df"))
    if isinstance(minimum_bytes, bool) or not isinstance(minimum_bytes, int) or minimum_bytes <= 0:
        raise ValueError("الحد الأدنى لازم يكون رقم بايت صحيح.")
    text = _text(payload)
    mounts = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        mount = parts[-1]
        number = None
        for candidate in reversed(parts[:-1]):
            if candidate.isdigit():
                number = int(candidate)
                break
        if number is None or not mount.startswith("/"):
            continue
        mounts.append({"mount": mount, "free_bytes": number,
                       "low": number < minimum_bytes})
    if not mounts:
        return _unknown(UNREADABLE.format("df"))
    low = [item["mount"] for item in mounts if item["low"]]
    return {"state": OK, "reason": "", "mounts": mounts, "low": low}


def snapshot(sources):
    """One picture of the four sources, each with its own state."""
    if not isinstance(sources, dict):
        raise ValueError(BAD_SOURCES)
    picture = {
        "services": failed_services(sources.get("services")),
        "packages": broken_packages(sources.get("packages")),
        "boot": last_boot(sources.get("boot")),
        "disks": free_space(sources.get("disks"), sources.get("minimum_bytes", 2 * 1024 ** 3)),
    }
    unknown = [name for name, part in picture.items() if part["state"] == UNKNOWN]
    picture["unknown"] = unknown
    picture["complete"] = not unknown
    picture["line"] = describe(picture)
    return picture


def describe(picture):
    """One Arabic line for the panel."""
    if not isinstance(picture, dict):
        raise ValueError(BAD_SOURCES)
    parts = []
    services = picture.get("services", {})
    if services.get("state") == OK:
        parts.append("{} خدمة فاشلة".format(len(services["items"])))
    packages = picture.get("packages", {})
    if packages.get("state") == OK:
        parts.append("{} حزمة محتاجة إصلاح".format(len(packages["items"])))
    disks = picture.get("disks", {})
    if disks.get("state") == OK:
        parts.append("{} قرص تحت الحد".format(len(disks["low"])))
    boot = picture.get("boot", {})
    if boot.get("state") == OK:
        parts.append("آخر إقلاع {}".format(boot["boot"]))
    if picture.get("unknown"):
        parts.append("مش مقروء: {}".format("، ".join(picture["unknown"])))
    return "؛ ".join(parts) if parts else "مفيش حاجة مقروءة."
