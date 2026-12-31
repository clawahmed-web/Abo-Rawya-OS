"""A repair as ordered steps: a verified snapshot first, a check after.

A repair is not one action. It is a snapshot, a proof that the snapshot can be
restored, the repair itself, a check afterwards, a comparison with what was
there before, and a line in the ledger. This module writes that order, and it
refuses to write it at all when `repair_guard` refuses the repair.

Four rules hold:

* No plan for a refused repair: the guard's reasons come back instead of steps.
* The snapshot comes first and it is verified before anything changes. A
  snapshot that was not verified is not a way back.
* Every plan ends with a check and a comparison against the before-state, so a
  repair that made things worse is caught rather than assumed good.
* A failed after-check means rollback, and the rollback is the catalogue's own
  snapshot restore, not an improvised undo.
"""
import repair_catalog
import repair_guard

BAD_REQUEST = "الخطة محتاجة طلب إصلاح."

SNAPSHOT = "snapshot"
VERIFY = "verify"
APPLY = "apply"
CHECK = "check"
COMPARE = "compare"
RECORD = "record"
KINDS = (SNAPSHOT, VERIFY, APPLY, CHECK, COMPARE, RECORD)

STEP_SNAPSHOT = "خد لقطة متحققة قبل أي تغيير."
STEP_VERIFY = "اتأكد إن اللقطة تترجع فعلاً قبل ما تلمس حاجة."
STEP_APPLY = "نفّذ الفعل «{}»."
STEP_CHECK = "افحص بعد الإصلاح بنفس اللي قاس العطل الأول."
STEP_COMPARE = "قارن الفحص اللي بعد باللي قبل."
STEP_RECORD = "سجّل المحاولة في السجل بسطر مش بيتغيّر."

REFUSED = "الخطة مش هتتكتب: الحارس رفض الفعل."
ROLLBACK = "لو الفحص اللي بعد فشل: رجوع من اللقطة المتحققة، مش إصلاح تاني."


def _step(order, kind, title, **extra):
    body = {"order": order, "kind": kind, "title": title}
    body.update(extra)
    return body


def plan(request, catalog=None, guard=None):
    """The ordered steps for a repair, or the reasons it will not happen."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    catalog = catalog or repair_catalog
    guard = guard or repair_guard
    answer = guard.check(request, catalog)
    if not answer["allowed"]:
        return {"action": request.get("action") or "", "allowed": False,
                "steps": [], "reasons": answer["reasons"], "rollback": ""}
    action = answer["action"]
    entry = catalog.get(action)
    steps = [
        _step(1, SNAPSHOT, STEP_SNAPSHOT, needs_snapshot=True),
        _step(2, VERIFY, STEP_VERIFY, verifies=1),
        _step(3, APPLY, STEP_APPLY.format(action), action=action,
              params=dict(request.get("params") or {})),
        _step(4, CHECK, STEP_CHECK),
        _step(5, COMPARE, STEP_COMPARE),
        _step(6, RECORD, STEP_RECORD, immutable=True),
    ]
    return {
        "action": action,
        "allowed": True,
        "steps": steps,
        "reasons": [],
        "rollback": ROLLBACK,
        "reversible": entry["reversible"],
        "risk": entry["risk"],
        "needs_owner_word": entry["needs_owner_word"],
    }


def describe(plan_result):
    """One Arabic line for the panel."""
    if not isinstance(plan_result, dict):
        raise ValueError(BAD_REQUEST)
    if not plan_result.get("allowed"):
        reasons = plan_result.get("reasons") or []
        return "{} {}".format(REFUSED, reasons[0] if reasons else "")
    return "خطة «{}» فيها {} خطوة، أولها لقطة متحققة وآخرها سطر في السجل.".format(
        plan_result["action"], len(plan_result["steps"]))


def after_check(plan_result, result):
    """Did the repair help, and does it need to go back?"""
    if not isinstance(plan_result, dict) or not isinstance(result, dict):
        raise ValueError(BAD_REQUEST)
    if not plan_result.get("allowed"):
        return {"ok": False, "rollback": False, "reason": REFUSED}
    verdict = result.get("verdict")
    if verdict == "better" or verdict == "same":
        return {"ok": True, "rollback": False, "reason": ""}
    if verdict == "worse":
        return {"ok": False, "rollback": True, "reason": "الفحص بعد الإصلاح طلع أوحش، فالرجوع من اللقطة."}
    return {"ok": False, "rollback": False,
            "reason": "الفحص ماقالش حاجة واضحة، فوقف ومش بنكمل."}


def is_complete(plan_result, results):
    """True only when every step ran and the after-check passed."""
    if not isinstance(plan_result, dict) or not plan_result.get("allowed"):
        return False
    if not isinstance(results, dict):
        return False
    if any(step["order"] not in results for step in plan_result["steps"]):
        return False
    return after_check(plan_result, results.get(4) or {})["ok"]
