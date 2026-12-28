"""Change a setting, keep the previous value, and write the file all at once.

The owner asked for settings that never break the desktop: a value is checked
before it is accepted, the value it replaced is kept so one step back is always
possible, and the file is written in a way that cannot leave half a file behind.

This module holds the rules and the history. It writes nothing: the save steps it
returns are performed by the caller, in the order given.
"""
MAX_HISTORY = 50
OPACITY_RANGE = (20, 100)
SCALE_RANGE = (80, 150)
MAX_SHORTCUT = 32
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
RANGES = {"opacity": OPACITY_RANGE, "scale": SCALE_RANGE}


def _result(state, settings, reason="", **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "settings": dict(settings), "reason": reason}
    result.update(extra)
    return result


def _whole(value, name, low, high):
    if type(value) is not int:
        raise ValueError("{} must be a whole number".format(name))
    if not low <= value <= high:
        raise ValueError("{} is outside {}..{}".format(name, low, high))
    return value


def change(settings, history, key, value):
    """Set one value if it is valid, keeping the previous value for one step back."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    if not isinstance(history, list):
        raise ValueError("the history must be a list")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("the key must be text")
    name = key.strip()
    if name in RANGES:
        low, high = RANGES[name]
        _whole(value, name, low, high)
    elif name == "shortcut":
        if not isinstance(value, str) or not value.strip():
            raise ValueError("a shortcut must be text")
        if len(value.strip()) > MAX_SHORTCUT:
            raise ValueError("the shortcut is too long")
        value = value.strip()
    else:
        return _result(REFUSED, settings, "{} is not a setting this screen owns".format(name),
                       key=name)
    if settings.get(name) == value:
        return _result(REFUSED, settings, "{} is already {}".format(name, value), key=name)
    updated = dict(settings)
    updated[name] = value
    entry = {"key": name, "from": settings.get(name), "to": value}
    kept = history + [entry]
    if len(kept) > MAX_HISTORY:
        kept = kept[-MAX_HISTORY:]
    return _result(OK, updated, "{} set to {}".format(name, value), key=name,
                   history=kept, entry=entry)


def undo(settings, history):
    """Take back the last change, or say there is nothing to take back."""
    if not isinstance(settings, dict) or not isinstance(history, list):
        raise ValueError("settings and history are required")
    if not history:
        return _result(REFUSED, settings, "there is nothing to undo", history=[])
    last = history[-1]
    if not isinstance(last, dict) or "key" not in last:
        raise ValueError("the history entry is not one this module wrote")
    restored = dict(settings)
    if last.get("from") is None:
        restored.pop(last["key"], None)
    else:
        restored[last["key"]] = last["from"]
    return _result(OK, restored, "{} returned to {}".format(last["key"], last.get("from")),
                   key=last["key"], history=history[:-1])


def reset(settings, defaults):
    """Return to the recorded defaults, and record the way back as one entry."""
    if not isinstance(settings, dict) or not isinstance(defaults, dict):
        raise ValueError("settings and defaults are required")
    if settings == defaults:
        return _result(REFUSED, settings, "the settings are already the defaults")
    return _result(OK, dict(defaults), "the defaults are back",
                   entry={"key": "*", "from": dict(settings), "to": dict(defaults)})


def save_steps(directory, filename, payload):
    """The ordered steps for a save that cannot leave half a file behind."""
    if not isinstance(directory, str) or not directory.startswith("/"):
        raise ValueError("the folder must be an absolute path")
    if not isinstance(filename, str) or not filename or "/" in filename:
        raise ValueError("the file name must be a plain name")
    if not isinstance(payload, str):
        raise ValueError("the payload must be text")
    return {
        "steps": [
            "write the payload to a temporary file in {}".format(directory),
            "flush the temporary file to the disk",
            "rename the temporary file over {}".format(filename),
            "flush the folder so the rename survives a power loss",
        ],
        "temporary": "{}/.{}".format(directory.rstrip("/"), filename + ".new"),
        "target": "{}/{}".format(directory.rstrip("/"), filename),
        "bytes": len(payload.encode("utf-8")),
    }


def describe(result):
    """Return one short English sentence describing a settings change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
