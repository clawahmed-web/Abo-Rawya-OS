"""One read-only readiness summary for an installation, from facts already gathered.

This module performs no I/O of its own: it takes the profile document, the storage
preflight summary and the driver summary that other read-only modules produced and
states plainly what is ready, what needs attention and what blocks. It never
partitions, formats, mounts, installs or writes anything.
"""
import install_profiles
from installer_profile_document import validate_document


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _non_negative_int(value, label):
    _require(isinstance(value, int) and not isinstance(value, bool) and value >= 0,
             "{} must be a non-negative integer".format(label))
    return value


def _storage_facts(storage):
    _require(isinstance(storage, dict), "storage summary must be a mapping")
    state = storage.get("state")
    _require(state in ("ok", "unavailable"), "storage summary state is not recognised")
    snapshots = storage.get("snapshots", [])
    _require(isinstance(snapshots, list), "storage snapshots must be a list")
    return {"state": state, "reason": storage.get("reason", "") or "", "snapshot_count": len(snapshots)}


def _driver_facts(drivers):
    _require(isinstance(drivers, dict), "driver summary must be a mapping")
    count = _non_negative_int(drivers.get("device_count"), "device_count")
    unbound = _non_negative_int(drivers.get("unbound_count"), "unbound_count")
    _require(unbound <= count, "unbound_count cannot exceed device_count")
    unbound_list = drivers.get("unbound", [])
    _require(isinstance(unbound_list, list), "unbound must be a list")
    return {"device_count": count, "unbound_count": unbound, "unbound": unbound_list}


def build_readiness(*, profile_document, storage_summary, driver_summary):
    """Return the readiness report for one installation profile.

    ``blocked`` means an installation must not start. ``attention`` means it can start
    but the user is being told about something real. ``ready`` means nothing known is
    outstanding — not that the installation is guaranteed to succeed.
    """
    document = validate_document(profile_document)
    storage = _storage_facts(storage_summary)
    drivers = _driver_facts(driver_summary)

    blockers = []
    warnings = []

    if storage["state"] != "ok":
        blockers.append("Storage facts are unavailable: {}".format(storage["reason"] or "no reason given"))

    planned = install_profiles.plan(document["selection"])
    if not planned["requested"]:
        blockers.append("The profile resolves to no packages at all")

    if drivers["unbound_count"]:
        warnings.append("{} device(s) have no kernel driver bound".format(drivers["unbound_count"]))
    if planned["external_requirements"]:
        warnings.append("{} external requirement(s) are separately licensed or verified".format(
            len(planned["external_requirements"])))
    if storage["state"] == "ok" and storage["snapshot_count"] == 0:
        warnings.append("No local recovery snapshot is recorded, so a rollback point is not proven")

    if blockers:
        state = "blocked"
    elif warnings:
        state = "attention"
    else:
        state = "ready"

    return {
        "state": state,
        "profile_name": document["name"],
        "language": document["language"],
        "selection": list(document["selection"]),
        "package_count": len(planned["requested"]),
        "external_requirements": list(planned["external_requirements"]),
        "storage": storage,
        "drivers": drivers,
        "blockers": blockers,
        "warnings": warnings,
    }


ARABIC_STATES = {"blocked": "مش هينفع يبدأ", "attention": "ينفع يبدأ مع نقطة للمراجعة",
                 "ready": "جاهز"}


def describe(report, language="en"):
    """Return one short sentence describing a readiness report.

    The screen that shows this sentence speaks Arabic, so the sentence is offered in
    Arabic too: the owner of the answer keeps owning the words, and no screen has to
    reword a verdict it did not give.
    """
    _require(isinstance(report, dict), "report must be a mapping")
    state = report.get("state")
    _require(state in ("ready", "attention", "blocked"), "report state is not recognised")
    name = report.get("profile_name") or "the selected profile"
    if language == "ar":
        return _describe_arabic(report, state, name)
    if state == "blocked":
        blockers = report.get("blockers") or []
        first = blockers[0] if blockers else "no reason given"
        return "{} cannot start: {}.".format(name, first)
    if state == "attention":
        return "{} can start with {} point(s) to review.".format(name, len(report.get("warnings") or []))
    return "{} is ready: {} package(s), nothing outstanding.".format(name, report.get("package_count", 0))


def _count_arabic(count, one, two, few, many):
    """Arabic has a form per count range, and a bare digit before a noun reads wrong."""
    if count == 1:
        return one
    if count == 2:
        return two
    if 3 <= count <= 10:
        return "{} {}".format(count, few)
    return "{} {}".format(count, many)


def _describe_arabic(report, state, name):
    """The same sentence for an Arabic screen, with the Latin name isolated."""
    import activity_log
    who = activity_log.isolate(name)
    if state == "blocked":
        blockers = report.get("blockers") or []
        first = blockers[0] if blockers else "من غير سبب مذكور"
        return "{}: {}".format(who, first)
    if state == "attention":
        warnings = len(report.get("warnings") or [])
        return "{} ينفع يبدأ، وفيه {} للمراجعة.".format(
            who, _count_arabic(warnings, "نقطة واحدة", "نقطتين", "نقاط", "نقطة"))
    packages = report.get("package_count", 0)
    return "{} جاهز: {}، ومفيش حاجة معلّقة.".format(
        who, _count_arabic(packages, "حزمة واحدة", "حزمتين", "حزم", "حزمة"))
