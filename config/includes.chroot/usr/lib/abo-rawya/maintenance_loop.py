"""One pass of the whole loop: detect, locate, explain, decide, check, record.

Every stage of this section already exists as its own module. This one walks
them in order for a single pass and says where the pass stopped and why. It runs
no repair: it decides whether one may run, and what the pass should record.

Four rules hold:

* The order is fixed and visible: detection, location, cause, guard, plan,
  attempt budget, after-check, ledger. A stage that was skipped is named as
  skipped, not passed.
* Two attempts is the ceiling, and a stop is a stop: a guard refusal, a missing
  verified snapshot or a stopped counter ends the pass without trying again.
* Nothing is called a success unless the after-check says better or the same.
* The pass always ends with a line for the ledger, even when it ends in "we do
  not know".
"""
import repair_attempts

DETECT = "detect"
LOCATE = "locate"
EXPLAIN = "explain"
GUARD = "guard"
PLAN = "plan"
BUDGET = "budget"
CHECK = "check"
LEDGER = "ledger"
STAGES = (DETECT, LOCATE, EXPLAIN, GUARD, PLAN, BUDGET, CHECK, LEDGER)

QUIET = "quiet"
REPAIRED = "repaired"
STOPPED = "stopped"
UNKNOWN = "unknown"
VERDICTS = (QUIET, REPAIRED, STOPPED, UNKNOWN)

MAX_ATTEMPTS = 2

BAD_INPUT = "الحلقة محتاجة نتيجة الكاشف."

QUIET_LINE = "مفيش عطل، فالحلقة مامشتش لأي إصلاح."
REPAIRED_LINE = "الإصلاح اتنفّذ والفحص طلع {}."
STOPPED_LINE = "الحلقة وقفت: {}"
UNKNOWN_LINE = "الحلقة وقفت من غير قرار: {}"


def _stage(name, state, note=""):
    return {"stage": name, "state": state, "note": note}


def stage_order():
    """The fixed order of one pass."""
    return list(STAGES)


def run(detection=None, location=None, causes=None, guard=None, plan=None,
        attempts=None, after_check=None, reason=""):
    """One pass, its trace, its verdict and the line to record."""
    if not isinstance(detection, dict):
        raise ValueError(BAD_INPUT)
    trace = []
    faults = list(detection.get("faults") or [])
    gaps = list(detection.get("gaps") or [])
    trace.append(_stage(DETECT, "fault" if faults else ("unknown" if gaps else "quiet"),
                        detection.get("line") or ""))

    if not faults:
        verdict = QUIET if not gaps else UNKNOWN
        for name in STAGES[1:]:
            trace.append(_stage(name, "skipped"))
        line = QUIET_LINE if verdict == QUIET else UNKNOWN_LINE.format("فيه مصدر مش مقروء")
        return {"verdict": verdict, "trace": trace, "attempts_used": 0,
                "needs_owner": False, "ledger_line": line, "line": line}

    placed = [item for item in (location or {}).get("locations") or [] if item.get("located")]
    trace.append(_stage(LOCATE, "located" if placed else "unknown",
                        "{} من {}".format(len(placed), len(faults))))

    named = [item for item in (causes or {}).get("causes") or []
             if item.get("confidence") not in (None, "", "unknown")]
    trace.append(_stage(EXPLAIN, "named" if named else "unknown", "{} من {}".format(len(named), len(faults))))

    if not placed:
        for name in STAGES[3:]:
            trace.append(_stage(name, "skipped"))
        line = UNKNOWN_LINE.format("المكان مش معروف")
        return {"verdict": UNKNOWN, "trace": trace, "attempts_used": 0,
                "needs_owner": True, "ledger_line": line, "line": line}

    if not isinstance(guard, dict) or not guard.get("allowed"):
        trace.append(_stage(GUARD, "refused", (guard or {}).get("reasons", [""])[0] if guard else ""))
        for name in STAGES[4:]:
            trace.append(_stage(name, "skipped"))
        line = STOPPED_LINE.format((guard or {}).get("reasons", ["الحارس رفض"])[0] if guard else "الحارس رفض")
        return {"verdict": STOPPED, "trace": trace, "attempts_used": 0,
                "needs_owner": True, "ledger_line": line, "line": line}
    trace.append(_stage(GUARD, "allowed", ""))

    if not isinstance(plan, dict) or not plan.get("allowed"):
        trace.append(_stage(PLAN, "refused", (plan or {}).get("reasons", [""])[0] if plan else ""))
        for name in STAGES[5:]:
            trace.append(_stage(name, "skipped"))
        line = STOPPED_LINE.format("الخطة مش جاهزة")
        return {"verdict": STOPPED, "trace": trace, "attempts_used": 0,
                "needs_owner": True, "ledger_line": line, "line": line}
    trace.append(_stage(PLAN, "ready", "{} خطوة".format(len(plan.get("steps") or []))))

    state = attempts if isinstance(attempts, dict) else repair_attempts.new_state()
    action = (plan.get("action") or "")
    decision = repair_attempts.decision(state, action)
    used = repair_attempts.failures_for(state, action)
    if not decision["allowed"]:
        trace.append(_stage(BUDGET, "stopped", decision["reason"]))
        for name in STAGES[6:]:
            trace.append(_stage(name, "skipped"))
        line = STOPPED_LINE.format(decision["reason"])
        return {"verdict": STOPPED, "trace": trace, "attempts_used": used,
                "needs_owner": True, "ledger_line": line, "line": line}
    trace.append(_stage(BUDGET, "allowed", decision["reason"]))

    if not isinstance(after_check, dict) or not after_check.get("ok"):
        trace.append(_stage(CHECK, "failed", (after_check or {}).get("reason", "") if after_check else ""))
        trace.append(_stage(LEDGER, "recorded", "محاولة فاشلة"))
        line = STOPPED_LINE.format((after_check or {}).get("reason") or "الفحص مافيش")
        return {"verdict": STOPPED, "trace": trace, "attempts_used": used + 1,
                "needs_owner": True, "ledger_line": line, "line": line}
    trace.append(_stage(CHECK, "passed", ""))
    trace.append(_stage(LEDGER, "recorded", "محاولة ناجحة"))
    line = REPAIRED_LINE.format("أحسن أو زي ما هو")
    return {"verdict": REPAIRED, "trace": trace, "attempts_used": used + 1,
            "needs_owner": False, "ledger_line": line, "line": line}


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or result.get("verdict") not in VERDICTS:
        raise ValueError(BAD_INPUT)
    return result["line"]


def is_repaired(result):
    """True only when the pass repaired and the check passed."""
    return isinstance(result, dict) and result.get("verdict") == REPAIRED


def stopped_at(result):
    """The first stage where the pass stopped, or nothing."""
    if not isinstance(result, dict):
        raise ValueError(BAD_INPUT)
    for item in result.get("trace") or []:
        if item.get("state") in ("refused", "stopped", "failed", "unknown"):
            return item["stage"]
    return None
