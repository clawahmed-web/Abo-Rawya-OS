"""Going back after a repair failed: from a verified snapshot, and only then.

The repair loop stops after two failures, and a check that came out worse stops
it too. What happens next is a rollback, and this module is the one place that
decides whether it may happen: it needs a real failure behind it, a snapshot
that was verified, and the file or system plan that already knows how to go
back (`rollback_plan` for files, `restore_gate` for the whole system).

Four rules hold:

* No rollback without a recorded failure: a rollback is an answer to something
  that failed, not a way to undo a repair that worked.
* No rollback from a snapshot that was not verified. An unverified snapshot is
  not a way back.
* The file plan must be safe on its own terms: a file that changed after the
  checkpoint, or one with no verified digest, is a refusal here, not a warning.
* Nothing here runs anything: the answer is allowed or refused, with the steps
  the other two modules already wrote.
"""
import rollback_plan
import restore_gate

TWO_FAILURES = "two_failures"
WORSE_CHECK = "worse_check"
OWNER_WORD = "owner_word"
TRIGGERS = (TWO_FAILURES, WORSE_CHECK, OWNER_WORD)

FILES = "files"
SYSTEM = "system"

BAD_REQUEST = "الرجوع محتاج طلب."
NO_FAILURE = "مفيش فشل مسجّل، فمفيش رجوع."
BAD_TRIGGER = "سبب الرجوع «{}» مش من الأسباب المسموحة."
NO_SNAPSHOT = "الرجوع محتاج لقطة متحققة."
NOT_VERIFIED = "اللقطة مش متحققة — مفيش رجوع."
FILES_NOT_SAFE = "خطة الملفات مش آمنة، فمفيش رجوع: {}"
UNKNOWN_FILES = "حالة الملفات مش معروفة، فمفيش رجوع من غير كلمة المالك."
REFUSED_BY_GATE = "بوابة الاستعادة رفضت: {}"
ALLOWED = "الرجوع مسموح من لقطة متحققة: {} خطوة."


def _snapshot_ok(snapshot):
    if not isinstance(snapshot, dict):
        return NO_SNAPSHOT
    if snapshot.get("verified") is not True:
        return NOT_VERIFIED
    return None


def rollback(request):
    """May this repair be rolled back, and by which steps?"""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    trigger = request.get("trigger")
    if not trigger:
        return _refused(NO_FAILURE)
    if trigger not in TRIGGERS:
        return _refused(BAD_TRIGGER.format(trigger))
    problem = _snapshot_ok(request.get("snapshot"))
    if problem:
        return _refused(problem)
    target = request.get("target") or FILES
    if target == FILES:
        try:
            plan = rollback_plan.plan(request.get("checkpoint") or {"entries": []},
                                      request.get("current") or {})
        except ValueError as error:
            return _refused(str(error), target=target)
        if plan["state"] == rollback_plan.UNKNOWN:
            return _refused(UNKNOWN_FILES, target=target)
        if not plan["safe"]:
            return _refused(FILES_NOT_SAFE.format(plan["line"]), target=target)
        return _allowed(target, plan["steps"], plan["line"])
    if target == SYSTEM:
        answer = restore_gate.gate({"target": SYSTEM,
                                    "snapshot": request.get("snapshot"),
                                    "media": request.get("media"),
                                    "free_gb": request.get("free_gb"),
                                    "confirm": request.get("confirm"),
                                    "in_progress": request.get("in_progress")})
        if not answer.get("ok"):
            return _refused(REFUSED_BY_GATE.format(answer.get("reason", "")), target=target)
        return _allowed(target, answer.get("steps") or [], restore_gate.READY)
    return _refused(BAD_TRIGGER.format(target), target=target)


def _refused(reason, target=FILES):
    return {"allowed": False, "target": target, "steps": [], "reasons": [reason],
            "line": reason}


def _allowed(target, steps, why):
    return {"allowed": True, "target": target, "steps": list(steps), "reasons": [],
            "line": ALLOWED.format(len(steps)), "why": why}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict):
        raise ValueError(BAD_REQUEST)
    return answer.get("line") or NO_FAILURE


def is_allowed(answer):
    """True only for a rollback that passed every rule."""
    return isinstance(answer, dict) and answer.get("allowed") is True


def for_attempts(state, action, snapshot, checkpoint=None, current=None):
    """A rollback request built from the attempt counter, or a refusal."""
    import repair_attempts
    decision = repair_attempts.decision(state, action)
    if not decision["needs_rollback"]:
        return _refused(NO_FAILURE)
    return rollback({"trigger": TWO_FAILURES, "snapshot": snapshot, "target": FILES,
                     "checkpoint": checkpoint, "current": current})
