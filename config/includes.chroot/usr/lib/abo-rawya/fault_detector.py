"""Telling a real fault from noise, from one honest snapshot.

`health_snapshot` says what the machine looks like. This module decides whether
any of it is a fault, and it refuses to call everything a fault: a service that
failed once and came back, a disk that is low but not full, and a source that
could not be read are three different things, and only the first of the three
that actually hurts the owner is a fault.

Four rules hold:

* A fault is something that stops the owner working: a unit still failed, a
  package database that needs repair, a disk under the floor, a boot that did
  not finish.
* Noise is named as noise, not hidden: a unit that already recovered, a disk
  that is low but above the floor.
* A source that could not be read is a gap, never a fault and never a pass.
* Nothing here repairs, restarts or reads anything. It turns one snapshot into
  findings with reasons.
"""
FAULT = "fault"
NOISE = "noise"
QUIET = "quiet"
UNKNOWN = "unknown"
VERDICTS = (FAULT, QUIET, UNKNOWN)

DISK_FLOOR_BYTES = 2 * 1024 ** 3
DISK_WARN_MULTIPLIER = 2

BAD_SNAPSHOT = "الكاشف محتاج لقطة من health_snapshot."

SERVICE_FAILED = "الخدمة {} فاشلة."
SERVICE_RECOVERED = "الخدمة {} فشلت ورجعت، فالده ضجة."
PACKAGE_BROKEN = "الحزمة {} محتاجة إصلاح."
DISK_LOW = "القرص {} أقل من الحد الآمن."
DISK_TIGHT = "القرص {} قريب من الحد، بس لسه فوقه."
BOOT_FAILED = "آخر إقلاع ماخلصش."
GAP = "مصدر مش مقروء: {}."


def _services(snapshot):
    part = snapshot.get("services") or {}
    if part.get("state") != "ok":
        return []
    recovered = snapshot.get("recovered") or ()
    findings = []
    for item in part.get("items") or []:
        name = item.get("name") or ""
        if not name:
            continue
        if name in recovered:
            findings.append({"kind": NOISE, "component": name, "reason": SERVICE_RECOVERED.format(name)})
        else:
            findings.append({"kind": FAULT, "component": name, "reason": SERVICE_FAILED.format(name)})
    return findings


def _packages(snapshot):
    part = snapshot.get("packages") or {}
    if part.get("state") != "ok":
        return []
    return [{"kind": FAULT, "component": name, "reason": PACKAGE_BROKEN.format(name)}
            for name in part.get("items") or [] if name]


def _disks(snapshot):
    part = snapshot.get("disks") or {}
    if part.get("state") != "ok":
        return []
    findings = []
    for item in part.get("mounts") or []:
        mount = item.get("mount") or ""
        free = item.get("free_bytes")
        if not mount or not isinstance(free, int):
            continue
        if free < DISK_FLOOR_BYTES:
            findings.append({"kind": FAULT, "component": mount, "reason": DISK_LOW.format(mount)})
        elif free < DISK_FLOOR_BYTES * DISK_WARN_MULTIPLIER:
            findings.append({"kind": NOISE, "component": mount, "reason": DISK_TIGHT.format(mount)})
    return findings


def _boot(snapshot):
    part = snapshot.get("boot") or {}
    if part.get("state") != "ok":
        return []
    if part.get("boot") == "failed":
        return [{"kind": FAULT, "component": "boot", "reason": BOOT_FAILED}]
    return []


def detect(snapshot):
    """Every finding, split into faults, noise and gaps."""
    if not isinstance(snapshot, dict):
        raise ValueError(BAD_SNAPSHOT)
    findings = _services(snapshot) + _packages(snapshot) + _disks(snapshot) + _boot(snapshot)
    faults = [item for item in findings if item["kind"] == FAULT]
    noise = [item for item in findings if item["kind"] == NOISE]
    gaps = [GAP.format(name) for name in snapshot.get("unknown") or []]
    if faults:
        verdict = FAULT
    elif snapshot.get("complete") is False:
        verdict = UNKNOWN
    else:
        verdict = QUIET
    return {"verdict": verdict, "faults": faults, "noise": noise, "gaps": gaps,
            "line": describe(verdict, faults, noise, gaps)}


def describe(verdict, faults, noise, gaps):
    """One Arabic line for the panel."""
    if verdict not in VERDICTS:
        raise ValueError("الحكم مش معروف.")
    if verdict == FAULT:
        return "فيه {} عطل: {}".format(len(faults), faults[0]["reason"])
    if verdict == UNKNOWN:
        return "مفيش عطل ظاهر، بس فيه {} مصدر مش مقروء.".format(len(gaps))
    if noise:
        return "مفيش عطل، و{} حاجة ضجة.".format(len(noise))
    return "مفيش عطل ظاهر."
