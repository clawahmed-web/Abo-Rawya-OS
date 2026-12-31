"""Two failures on the same repair is a stop, a rollback and a report.

A repair that failed once might have failed for a passing reason. A repair that
failed twice on the same action is not going to be fixed by trying it a third
time, so this module counts, and at two it stops: no more attempts, roll back
from the verified snapshot, and say so in a line the owner reads.

Four rules hold:

* Two real failures on the same action is the limit, and it is a stop, not a
  warning.
* A success clears the count for that action; a stop clears nothing.
* An attempt that did not finish counts as neither a failure nor a success: it
  cannot move the count either way, and it is not evidence the repair works.
* Once stopped, nothing else is allowed, whatever action is asked for.
"""
FAILED = "failed"
DONE = "done"
UNKNOWN = "unknown"

LIMIT = 2

BAD_STATE = "العدّاد محتاج حالة من new_state."
BAD_ATTEMPT = "المحاولة لازم تكون قاموس فيها فعل ونتيجة."
BAD_VERDICT = "النتيجة «{}» مش معروفة."

STOP_LINE = "وقفنا بعد فشلين على «{}»: مفيش محاولة تالتة، رجوع من اللقطة المتحققة، وبلاغ للمالك."
STOPPED_ALREADY = "الحلقة واقفة أصلاً بعد فشلين على «{}»."
ONE_FAILURE = "فشل واحد على «{}»؛ محاولة تانية مسموحة، وبعدها وقف."
READY = "«{}» مسموح: مفيش فشل متراكم عليه."
SUCCESS_LINE = "«{}» نجح، والعدّاد اتصفّر."
UNKNOWN_LINE = "«{}» ماتنفّذش، فمش بيتحسب نجاح ولا فشل."


def new_state():
    """No attempts yet."""
    return {"attempts": [], "stopped": False, "stopped_on": ""}


def _consecutive(state, action):
    count = 0
    for attempt in reversed(state.get("attempts") or []):
        if attempt.get("action") != action:
            continue
        if attempt.get("verdict") == FAILED:
            count += 1
            continue
        if attempt.get("verdict") == UNKNOWN:
            continue
        break
    return count


def record(state, attempt):
    """A new state with one more attempt. The input is left alone."""
    if not isinstance(state, dict):
        raise ValueError(BAD_STATE)
    if not isinstance(attempt, dict):
        raise ValueError(BAD_ATTEMPT)
    action = attempt.get("action")
    verdict = attempt.get("verdict")
    if not action:
        raise ValueError(BAD_ATTEMPT)
    if verdict not in (FAILED, DONE, UNKNOWN):
        raise ValueError(BAD_VERDICT.format(verdict))
    attempts = list(state.get("attempts") or [])
    attempts.append({"action": action, "verdict": verdict, "when": attempt.get("when", "")})
    new = {"attempts": attempts, "stopped": bool(state.get("stopped")), "stopped_on": state.get("stopped_on", "")}
    if verdict == FAILED and _consecutive(new, action) >= LIMIT:
        new["stopped"] = True
        new["stopped_on"] = action
    return new


def decision(state, action):
    """May this action be tried, and does it need a rollback?"""
    if not isinstance(state, dict):
        raise ValueError(BAD_STATE)
    if state.get("stopped"):
        stopped_on = state.get("stopped_on") or action
        line = STOP_LINE if action == stopped_on else STOPPED_ALREADY
        return {"allowed": False, "needs_rollback": True,
                "reason": line.format(stopped_on), "count": _consecutive(state, action)}
    failures = _consecutive(state, action)
    if failures >= LIMIT:
        return {"allowed": False, "needs_rollback": True,
                "reason": STOP_LINE.format(action), "count": failures}
    if failures == 1:
        return {"allowed": True, "needs_rollback": False,
                "reason": ONE_FAILURE.format(action), "count": failures}
    return {"allowed": True, "needs_rollback": False, "reason": READY.format(action), "count": failures}


def failures_for(state, action):
    """How many times in a row this action has failed."""
    if not isinstance(state, dict):
        raise ValueError(BAD_STATE)
    return _consecutive(state, action)


def report_line(state, action=""):
    """One Arabic line about where the loop stands."""
    if not isinstance(state, dict):
        raise ValueError(BAD_STATE)
    if state.get("stopped"):
        return STOP_LINE.format(state.get("stopped_on") or action)
    if action:
        failures = _consecutive(state, action)
        succeeded = any(item.get("action") == action and item.get("verdict") == DONE
                        for item in state.get("attempts") or [])
        if failures == 0 and succeeded and not state.get("stopped"):
            return SUCCESS_LINE.format(action)
        return decision(state, action)["reason"]
    return READY.format(action or "الإصلاح") if not (state.get("attempts") or []) else ONE_FAILURE.format(
        (state.get("attempts") or [{}])[-1].get("action", "الإصلاح"))


def is_stopped(state):
    """True when the loop must not try anything else."""
    if not isinstance(state, dict):
        raise ValueError(BAD_STATE)
    return bool(state.get("stopped"))
