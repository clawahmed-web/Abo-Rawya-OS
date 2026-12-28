"""A file dropped on the mascot: looked at first, approved once, and never gone for good.

The owner asked that dropping a file on the mascot never means it is read, and that
a delete is a confirmation and a trip to the bin he can empty himself. This module
is that agreement: every action on a dropped file asks first, the answer covers one
action on one path and nothing else, the answer goes stale, and a delete is always
recoverable for a while.

It touches no file. It returns what may be done, and the caller does it.
"""
ACTIONS = ("preview", "read", "delete")
NEEDS_APPROVAL = ("read", "delete")
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
TRASH_DAYS = 30
GRANT_SECONDS = 300
MAX_PATH = 1024


def _action(value):
    if not isinstance(value, str) or value.strip() not in ACTIONS:
        raise ValueError("that is not something that can be done to a dropped file")
    return value.strip()


def _path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a dropped file needs a path")
    text = value.strip()
    if len(text) > MAX_PATH:
        raise ValueError("the path is too long")
    return text


def _grant(value):
    if not isinstance(value, dict):
        raise ValueError("an answer must be a mapping")
    action = _action(value.get("action"))
    path = _path(value.get("path"))
    allowed = value.get("allowed")
    if not isinstance(allowed, bool):
        raise ValueError("an answer is yes or no")
    at = value.get("at", 0)
    if isinstance(at, bool) or not isinstance(at, int) or at < 0:
        raise ValueError("an answer carries the second it was given")
    return {"action": action, "path": path, "allowed": allowed, "at": at}


def ask(action, path):
    """What has to happen before this action on this file may go ahead."""
    wanted = _action(action)
    target = _path(path)
    if wanted == "preview":
        return {"state": OK, "action": wanted, "path": target, "needs_approval": False,
                "reason": "a preview shows the file without opening its contents"}
    return {"state": OK, "action": wanted, "path": target, "needs_approval": True,
            "reason": "{} needs your yes for this file".format(wanted)}


def answer(action, path, allowed, at=0):
    """The owner's answer about one action on one file."""
    wanted = _action(action)
    target = _path(path)
    if isinstance(allowed, bool) is False:
        raise ValueError("an answer is yes or no")
    if isinstance(at, bool) or not isinstance(at, int) or at < 0:
        raise ValueError("an answer carries the second it was given")
    grant = {"action": wanted, "path": target, "allowed": allowed, "at": at}
    if not allowed:
        return dict(grant, state=REFUSED, reason="you said no to {} on this file".format(wanted))
    if wanted == "delete":
        return dict(grant, state=OK, trash=True, recoverable_days=TRASH_DAYS,
                    reason="moved to the bin, and it can come back for {} days".format(TRASH_DAYS))
    return dict(grant, state=OK, reason="yes to {} on this file".format(wanted))


def covers(grant, action, path, now=None):
    """Whether this answer allows that action on that file right now."""
    kept = _grant(grant)
    wanted = _action(action)
    target = _path(path)
    if not kept["allowed"]:
        return False
    if kept["action"] != wanted or kept["path"] != target:
        return False
    if now is None:
        return True
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise ValueError("the time now is a whole number of seconds")
    if now < kept["at"]:
        raise ValueError("the time now cannot be before the answer")
    return now - kept["at"] <= GRANT_SECONDS


def allowed(grant, action, path, now=None):
    """The same question as covers, said as a result the caller can read."""
    ok = covers(grant, action, path, now)
    return {"state": OK if ok else REFUSED, "allowed": ok,
            "reason": ("{} is allowed on this file".format(_action(action)) if ok
                       else "{} is not allowed on this file".format(_action(action)))}


def stale(grant, now):
    """Whether an answer is too old to be used."""
    kept = _grant(grant)
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise ValueError("the time now is a whole number of seconds")
    if now < kept["at"]:
        raise ValueError("the time now cannot be before the answer")
    return now - kept["at"] > GRANT_SECONDS


def describe(result):
    """One short English sentence describing an answer."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned answer")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
