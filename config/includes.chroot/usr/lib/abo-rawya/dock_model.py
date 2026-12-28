"""The dock: what is pinned, in what order, and what is running right now.

The owner asked for a dock he can arrange himself: pin an application, take one
off, move it, and see at a glance which applications are open. This module is the
list itself and the rules around it. It stores nothing, draws nothing and starts
nothing: the caller keeps the list it returns and paints the indicators it reads.

A refused change returns the list unchanged, with the reason, so a click that
cannot happen never leaves the dock half-arranged.
"""
MAX_ITEMS = 12
MAX_NAME = 80
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
IDLE = "idle"
RUNNING = "running"
FOCUSED = "focused"


def _result(state, items, reason="", **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "items": list(items), "reason": reason}
    result.update(extra)
    return result


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("an application name must be text")
    if len(value.strip()) > MAX_NAME:
        raise ValueError("the application name is too long")
    return value.strip()


def normalise(items, available=None):
    """Clean a stored list: names only, no duplicates, known applications only, capped."""
    if not isinstance(items, (list, tuple)):
        raise ValueError("the dock must be a list")
    cleaned = []
    for item in items:
        try:
            name = _name(item)
        except ValueError:
            continue
        if available is not None and name not in available:
            continue
        if name in cleaned:
            continue
        cleaned.append(name)
        if len(cleaned) == MAX_ITEMS:
            break
    return cleaned


def pin(items, app, available=None):
    """Put an application on the dock at the end."""
    current = normalise(items, available)
    name = _name(app)
    if available is not None and name not in available:
        return _result(REFUSED, current, "this application is not installed")
    if name in current:
        return _result(REFUSED, current, "it is already on the dock", duplicate=True)
    if len(current) >= MAX_ITEMS:
        return _result(REFUSED, current, "the dock already holds {}".format(MAX_ITEMS),
                       full=True)
    return _result(OK, current + [name], "pinned {}".format(name), app=name)


def unpin(items, app):
    """Take an application off the dock; the application itself is untouched."""
    current = normalise(items)
    name = _name(app)
    if name not in current:
        return _result(REFUSED, current, "it is not on the dock")
    return _result(OK, [item for item in current if item != name],
                   "removed {} from the dock".format(name), app=name)


def move(items, app, position):
    """Move an application to a position, counting from zero; out of range is clamped."""
    current = normalise(items)
    name = _name(app)
    if type(position) is not int:
        raise ValueError("the position must be a whole number")
    if name not in current:
        return _result(REFUSED, current, "it is not on the dock")
    rest = [item for item in current if item != name]
    index = max(0, min(position, len(rest)))
    rest.insert(index, name)
    return _result(OK, rest, "moved {} to position {}".format(name, index),
                   app=name, position=index)


def indicators(items, running=(), focused=None):
    """Say, for every pinned application, whether it is open or in front."""
    current = normalise(items)
    if not isinstance(running, (list, tuple, set, frozenset)):
        raise ValueError("the running list must be a collection of names")
    open_names = set()
    for name in running:
        try:
            open_names.add(_name(name))
        except ValueError:
            continue
    if focused is not None:
        focused = _name(focused)
    rows = []
    for name in current:
        if name == focused and name in open_names:
            state = FOCUSED
        elif name in open_names:
            state = RUNNING
        else:
            state = IDLE
        rows.append({"app": name, "indicator": state})
    return rows


def describe(result):
    """Return one short English sentence describing a dock change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
