"""A file that was checked once is checked again before it is launched.

The owner's rule is that nothing runs here on the strength of an old check: a
file is examined, and the moment before it runs the same facts are read again. If
anything moved - the size, the modification time or the digest - the launch is
refused and the reason is said plainly, instead of running something that is no
longer the file that was approved.

This module is the comparison only. It opens nothing, runs nothing, and reads no
file: the caller passes the recorded facts and the fresh facts it just measured.
"""
ALLOW = "allow"
REFUSE = "refuse"
STATES = (ALLOW, REFUSE)
REASONS = {
    "missing": "the file is not there any more",
    "changed-size": "the file size changed since it was checked",
    "changed-time": "the file was modified since it was checked",
    "changed-digest": "the file content no longer matches the checked digest",
    "no-digest": "the checked record carries no digest to compare",
    "unreadable": "the file could not be read for the check",
    "unapproved": "no approval was recorded for this file",
}


def _result(state, reason, **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "reason": reason}
    result.update(extra)
    return result


def _size(value, name):
    if type(value) is not int or value < 0:
        raise ValueError("{} must be a whole number of bytes".format(name))
    return value


def _digest(value, name, required=False):
    if value is None and not required:
        return None
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("{} must be a 64 character digest".format(name))
    lowered = value.lower()
    if any(char not in "0123456789abcdef" for char in lowered):
        raise ValueError("{} must be hexadecimal".format(name))
    return lowered


def guard_launch(approved, current):
    """Compare an approved record with the facts read just before launch."""
    if not isinstance(approved, dict) or not isinstance(current, dict):
        raise ValueError("the approved and current records must be mappings")
    if not approved.get("path"):
        return _result(REFUSE, REASONS["unapproved"])
    if not current.get("present", True):
        return _result(REFUSE, REASONS["missing"])
    if current.get("readable") is False:
        return _result(REFUSE, REASONS["unreadable"])
    approved_size = _size(approved.get("size"), "the approved size")
    current_size = _size(current.get("size"), "the current size")
    approved_digest = _digest(approved.get("sha256"), "the approved digest")
    current_digest = _digest(current.get("sha256"), "the current digest")
    if current_size != approved_size:
        return _result(REFUSE, REASONS["changed-size"],
                       approved_size=approved_size, current_size=current_size)
    if approved_digest is None:
        return _result(REFUSE, REASONS["no-digest"])
    if current_digest is None:
        return _result(REFUSE, REASONS["unreadable"])
    if current_digest != approved_digest:
        return _result(REFUSE, REASONS["changed-digest"])
    approved_time = approved.get("mtime")
    current_time = current.get("mtime")
    if approved_time is not None and current_time is not None:
        if type(approved_time) not in (int, float) or type(current_time) not in (int, float):
            raise ValueError("modification times must be numbers")
        if current_time > approved_time:
            return _result(REFUSE, REASONS["changed-time"])
    return _result(ALLOW, "the file is the one that was checked",
                   size=current_size, sha256=current_digest)


def describe(result):
    """Return one short English sentence describing a launch decision."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned decision")
    if result["state"] == ALLOW:
        return "Launch allowed: the file still matches its checked digest."
    return "Launch refused: {}.".format(result.get("reason", "the file could not be verified"))
