"""What was true last time, so today can be compared with something.

A snapshot alone says what is. It cannot say what changed, and "changed" is
often the difference between a machine that is fine and one that is drifting
into a fault. This module keeps the small part of a snapshot worth remembering,
and compares today's snapshot with it.

Four rules hold:

* The baseline keeps identities, not prose: the names of the failed units, the
  broken packages, the low mounts, and how the last boot ended.
* No baseline is not the same as an empty baseline. Without one the answer is
  unknown, and unknown is never reported as "nothing changed".
* A source that could not be read today is a gap, and a gap is not a pass.
* Nothing here writes a file. The caller stores the record where it stores
  everything else.
"""
OK = "ok"
UNKNOWN = "unknown"
STATES = (OK, UNKNOWN)

NEW = "new"
GONE = "gone"
SAME = "same"

BAD_BASELINE = "خط الأساس لازم يكون خريطة."
BAD_SNAPSHOT = "المقارنة محتاجة لقطة من health_snapshot."
NO_BASELINE = "مفيش خط أساس، فمفيش مقارنة."
CHANGED = "فيه {} جديد و{} اتحل."
STEADY = "زي آخر مرة."
GAP = "فيه مصدر مش مقروء النهاردة: {}."


def _names(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError(BAD_BASELINE)
    clean = []
    for item in values:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(BAD_BASELINE)
        if item.strip() not in clean:
            clean.append(item.strip())
    return sorted(clean)


def remember(snapshot):
    """The small part of a snapshot worth keeping for next time."""
    if not isinstance(snapshot, dict):
        raise ValueError(BAD_SNAPSHOT)
    services = snapshot.get("services") or {}
    packages = snapshot.get("packages") or {}
    disks = snapshot.get("disks") or {}
    boot = snapshot.get("boot") or {}
    return {
        "services": sorted(item.get("name") for item in services.get("items") or []
                           if item.get("name")),
        "packages": sorted(name for name in packages.get("items") or [] if name),
        "low_mounts": sorted(disks.get("low") or []),
        "boot": boot.get("boot") if boot.get("state") == OK else None,
        "unknown": sorted(snapshot.get("unknown") or []),
    }


def _part(baseline, key):
    return _names(baseline.get(key) or [])


def compare(baseline, snapshot):
    """What is new, what went away, and what could not be read today."""
    if baseline is None:
        return {"state": UNKNOWN, "reason": NO_BASELINE, "new": [], "gone": [], "gaps": [],
                "line": NO_BASELINE}
    if not isinstance(baseline, dict):
        raise ValueError(BAD_BASELINE)
    today = remember(snapshot)
    known = {key: _part(baseline, key) for key in ("services", "packages", "low_mounts")}

    new = []
    gone = []
    for key in ("services", "packages", "low_mounts"):
        for name in today[key]:
            if name not in known[key]:
                new.append({"kind": key, "name": name})
        for name in known[key]:
            if name not in today[key]:
                gone.append({"kind": key, "name": name})

    gaps = today["unknown"]
    state = OK
    line = CHANGED.format(len(new), len(gone)) if (new or gone) else STEADY
    if gaps:
        line += " " + GAP.format("، ".join(gaps))
    return {"state": state, "reason": "", "new": new, "gone": gone, "gaps": gaps,
            "same": [item for item in today["services"] if item in known["services"]],
            "line": line}


def describe(state, new, gone, gaps):
    """One Arabic line for the panel."""
    if state not in STATES:
        raise ValueError("الحالة مش معروفة.")
    if state == UNKNOWN:
        return NO_BASELINE
    if new or gone:
        line = CHANGED.format(len(new), len(gone))
    else:
        line = STEADY
    if gaps:
        line += " " + GAP.format("، ".join(gaps))
    return line
