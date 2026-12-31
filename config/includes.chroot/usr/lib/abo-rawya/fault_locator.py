"""Where the fault is, and never a guess about where it is.

`fault_detector` says a fault exists and names the thing that is failing. This
module answers the next question: which component is that, what kind of thing
is it, and where does it live on the machine. It only names a place when a rule
matches the evidence it was given. A name that matches nothing comes back as
"المكان مش معروف" with what was checked, and a name that matches two kinds of
component comes back as ambiguous with both candidates, because picking one of
them would be a guess dressed as an answer.

Four rules hold:

* One rule, one kind: a unit is a service, a package is a package, a mount path
  is a mount, the boot is the boot. Nothing is inferred past the rule that
  matched.
* A path is only as good as its source: `evidence` when the snapshot or the
  caller supplied it, `convention` when it is the standard unit directory, and
  no path at all when neither applies.
* Two matches is ambiguity, not a preference: both candidates are reported.
* Nothing here reads the machine, restarts anything or repairs anything. It
  maps a finding to a place and hands back a read-only next step.
"""
SERVICE = "service"
PACKAGE = "package"
MOUNT = "mount"
BOOT = "boot"
UNKNOWN = "unknown"
AMBIGUOUS = "ambiguous"
KINDS = (SERVICE, PACKAGE, MOUNT, BOOT, UNKNOWN, AMBIGUOUS)

UNIT_DIR = "/usr/lib/systemd/system"

BAD_FINDING = "المحدد محتاج عَرَض من fault_detector."
BAD_EVIDENCE = "الدليل لازم يكون قاموس."

NOTHING_TO_LOCATE = "مفيش عَرَض أحدد مكانه."
NO_COMPONENT = "العَرَض من غير اسم مكوّن، فالمكان مش معروف."
UNKNOWN_PLACE = "المكان مش معروف: الاسم «{}» مش مطابق أي خدمة أو حزمة أو قرص أو الإقلاع."
AMBIGUOUS_PLACE = "الاسم «{}» مطابق أكتر من حاجة ({})."
NO_PATH = "المسار مش معروف."

SERVICE_STEP = "اقرا سجل الوحدة للقراءة بس: journalctl -u {} --no-pager -n 50."
PACKAGE_STEP = "اقرا حالة الحزمة وسبب كسر الاعتماديات قبل أي تصرف: dpkg -s {}."
MOUNT_STEP = "شوف أكبر مستهلك للمساحة في {} للقراءة بس، قبل أي حذف."
BOOT_STEP = "اقرا آخر إقلاع: journalctl -b -1 --no-pager -n 50."
UNKNOWN_STEP = "محتاج سجل أو مصدر زيادة من المالك قبل أي تصرف."
AMBIGUOUS_STEP = "الاسم في أكتر من مكان: اقرا الاتنين قبل ما تحدد واحد."


def _evidence(snapshot, evidence):
    """The names we are allowed to match against, and where they came from."""
    if evidence is not None and not isinstance(evidence, dict):
        raise ValueError(BAD_EVIDENCE)
    given = dict(evidence or {})
    units = list(given.get("units") or [])
    packages = list(given.get("packages") or [])
    mounts = list(given.get("mounts") or [])
    if isinstance(snapshot, dict) and not (units or packages or mounts):
        services = snapshot.get("services") or {}
        if services.get("state") == "ok":
            units = [item.get("name") for item in services.get("items") or [] if item.get("name")]
        pack = snapshot.get("packages") or {}
        if pack.get("state") == "ok":
            packages = [name for name in pack.get("items") or [] if name]
        disks = snapshot.get("disks") or {}
        if disks.get("state") == "ok":
            mounts = [item.get("mount") for item in disks.get("mounts") or [] if item.get("mount")]
    return {
        "units": units,
        "packages": packages,
        "mounts": mounts,
        "paths": dict(given.get("paths") or {}),
        "dependencies": dict(given.get("dependencies") or {}),
    }


def _candidates(component, found):
    return ["{}: {}".format(kind, component) for kind in found]


def _path_for(kind, component, evidence):
    """(path, source) where source is evidence, convention or None."""
    known = evidence["paths"].get(component)
    if known:
        return known, "evidence"
    if kind == MOUNT:
        return component, "evidence"
    if kind == SERVICE:
        name = component if "." in component else component + ".service"
        return "{}/{}".format(UNIT_DIR, name), "convention"
    return None, None


def _reason(kind, component, where):
    if kind == SERVICE:
        return "المكان: خدمة «{}»{}.".format(component, "" if not where else " في " + where)
    if kind == PACKAGE:
        return "المكان: حزمة «{}»{}.".format(component, "" if not where else " في " + where)
    if kind == MOUNT:
        return "المكان: قرص «{}».".format(component)
    if kind == BOOT:
        return "المكان: الإقلاع نفسه."
    return UNKNOWN_PLACE.format(component)


def _step(kind, component):
    if kind == SERVICE:
        return SERVICE_STEP.format(component)
    if kind == PACKAGE:
        return PACKAGE_STEP.format(component)
    if kind == MOUNT:
        return MOUNT_STEP.format(component)
    if kind == BOOT:
        return BOOT_STEP.format(component)
    if kind == AMBIGUOUS:
        return AMBIGUOUS_STEP
    return UNKNOWN_STEP


def _result(kind, component, where=None, path_source=None, candidates=(), related=(), reason=""):
    return {
        "kind": kind,
        "component": component,
        "where": where,
        "path_source": path_source,
        "candidates": list(candidates),
        "related": list(related),
        "next_step": _step(kind, component),
        "reason": reason,
        "located": kind in (SERVICE, PACKAGE, MOUNT, BOOT),
    }


def locate(finding, snapshot=None, evidence=None):
    """One finding in, one place out. Never a guess."""
    if not isinstance(finding, dict):
        raise ValueError(BAD_FINDING)
    component = (finding.get("component") or "").strip() if isinstance(finding.get("component"), str) else ""
    if not component:
        return _result(UNKNOWN, "", reason=NO_COMPONENT)
    known = _evidence(snapshot, evidence)
    found = []
    if component == "boot" and (snapshot is None or (snapshot.get("boot") or {}).get("state") == "ok"):
        found.append(BOOT)
    if component in known["mounts"]:
        found.append(MOUNT)
    if component in known["units"]:
        found.append(SERVICE)
    if component in known["packages"]:
        found.append(PACKAGE)
    related = known["dependencies"].get(component) or ()
    if len(found) > 1:
        return _result(AMBIGUOUS, component, candidates=_candidates(component, found),
                       related=related, reason=AMBIGUOUS_PLACE.format(component, "، ".join(found)))
    if not found:
        return _result(UNKNOWN, component, related=related, reason=UNKNOWN_PLACE.format(component))
    kind = found[0]
    where, source = _path_for(kind, component, known)
    return _result(kind, component, where=where, path_source=source, related=related,
                   reason=_reason(kind, component, where))


def locate_all(report, snapshot=None, evidence=None):
    """Every fault in a detector report, plus what could not be placed."""
    if not isinstance(report, dict):
        raise ValueError(BAD_FINDING)
    faults = report.get("faults") or []
    places = [locate(item, snapshot=snapshot, evidence=evidence) for item in faults]
    unread = list(report.get("gaps") or [])
    placed = [item for item in places if item["located"]]
    return {
        "locations": places,
        "placed": placed,
        "unplaced": [item for item in places if not item["located"]],
        "unread": unread,
        "line": describe(places, unread),
    }


def describe(places, unread=()):
    """One Arabic line for the panel."""
    if not places:
        if unread:
            return "مفيش عطل أحدد مكانه، و{} مصدر مش مقروء.".format(len(unread))
        return NOTHING_TO_LOCATE
    placed = [item for item in places if item["located"]]
    if len(placed) == len(places):
        return "المكان اتحدد لـ{} عطل: {}.".format(len(places), places[0]["reason"])
    if not placed:
        return "فيه {} عطل، ومكانهم مش معروف من غير تخمين.".format(len(places))
    return "المكان اتحدد لـ{} من {} عطل، والباقي مش معروف.".format(len(placed), len(places))


def is_located(place):
    """True only for a place a rule actually matched."""
    if not isinstance(place, dict):
        return False
    return place.get("kind") in (SERVICE, PACKAGE, MOUNT, BOOT) and bool(place.get("component"))
