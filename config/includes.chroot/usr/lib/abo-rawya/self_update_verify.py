"""After a self-update: did it work, and if not, go back.

`self_update_plan` decides whether an update may be planned and `self_update_gate`
holds the cap. This module is the last step: it reads the checks that ran after
the update and answers one of three things — keep it, go back, or we do not
know. A check that did not run is not a pass, and an empty check list is not
success: both come back as "we do not know", because a silent update is exactly
the failure this module exists to catch.

Four rules hold:

* Every expected check has to be there and pass. A missing check is unknown, not
  green.
* One failed check is enough to go back, and the failing names are reported.
* No checks at all is unknown: nothing was proven, so nothing is kept.
* Going back is a request to `repair_rollback`, from the verified snapshot, with
  the trigger recorded as a worse check.
"""
KEEP = "keep"
ROLLBACK = "rollback"
UNKNOWN = "unknown"
VERDICTS = (KEEP, ROLLBACK, UNKNOWN)

BAD_REQUEST = "الفحص محتاج طلب."
BAD_CHECK = "كل فحص محتاج اسم ونتيجة."
BAD_SNAPSHOT = "الرجوع محتاج لقطة متحققة."

KEEP_LINE = "التحديث لـ{} عدّى {} فحص، فالتحديث بيفضل."
ROLLBACK_LINE = "{} فحص فشل بعد التحديث لـ{}: {} — الرجوع من اللقطة."
MISSING_LINE = "{} فحص ماتشغّلش، فمفيش دليل إن التحديث شغال."
NO_CHECKS_LINE = "مفيش ولا فحص بعد التحديث، فمفيش دليل إنه شغال."


def _checks(value):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise ValueError(BAD_CHECK)
    clean = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError(BAD_CHECK)
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(BAD_CHECK)
        clean.append({"name": name.strip(), "ok": item.get("ok") is True})
    return clean


def _names(value):
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def verify(request):
    """Keep it, go back, or say we do not know."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    checks = _checks(request.get("checks"))
    expected = _names(request.get("expected"))
    ran = {item["name"]: item["ok"] for item in checks}
    failed = [item["name"] for item in checks if not item["ok"]]
    missing = [name for name in expected if name not in ran]
    if not checks:
        return {"verdict": UNKNOWN, "failed": [], "missing": missing,
                "checked": 0, "line": NO_CHECKS_LINE}
    if failed:
        return {"verdict": ROLLBACK, "failed": failed, "missing": missing,
                "checked": len(checks),
                "line": ROLLBACK_LINE.format(len(failed), request.get("to", ""), "، ".join(failed))}
    if missing:
        return {"verdict": UNKNOWN, "failed": [], "missing": missing,
                "checked": len(checks), "line": MISSING_LINE.format(len(missing))}
    return {"verdict": KEEP, "failed": [], "missing": [], "checked": len(checks),
            "line": KEEP_LINE.format(request.get("to", ""), len(checks))}


def rollback_request(request, target="files"):
    """The rollback to run when the checks said go back."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    snapshot = request.get("snapshot")
    if not isinstance(snapshot, dict) or snapshot.get("verified") is not True:
        raise ValueError(BAD_SNAPSHOT)
    return {
        "trigger": "worse_check",
        "snapshot": snapshot,
        "target": target,
        "checkpoint": request.get("checkpoint"),
        "current": request.get("current"),
        "media": request.get("media"),
        "free_gb": request.get("free_gb"),
        "confirm": request.get("confirm"),
        "in_progress": request.get("in_progress"),
    }


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("verdict") not in VERDICTS:
        raise ValueError(BAD_REQUEST)
    return answer["line"]


def is_kept(answer):
    """True only when every expected check ran and passed."""
    return isinstance(answer, dict) and answer.get("verdict") == KEEP


def needs_rollback(answer):
    """True only for a failed check."""
    return isinstance(answer, dict) and answer.get("verdict") == ROLLBACK
