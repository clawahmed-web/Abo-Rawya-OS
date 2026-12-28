"""Keep one application's Wine prefix, and put it back without surprises.

Every application and game gets its own prefix, which is what keeps one program's
registry and files away from another's. That also means the prefix is the thing
worth copying: the owner's rule is that a prefix can be backed up and restored,
and that a restore never lands on a prefix that is still in use or on a backup
that is incomplete.

This module decides both: whether a backup fits, and whether a restore may run.
It copies nothing, deletes nothing and reads no directory - the caller passes the
numbers and the state it already has.
"""
GIB = 1024 ** 3
KEEP_BACKUPS = 3
RESERVE_MIB = 2048
ALLOW = "allow"
REFUSE = "refuse"
STATES = (ALLOW, REFUSE)


def _result(state, reasons, **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "reasons": list(reasons)}
    result.update(extra)
    return result


def _whole(value, name, low, high):
    if type(value) is not int:
        raise ValueError("{} must be a whole number".format(name))
    if not low <= value <= high:
        raise ValueError("{} is outside {}..{}".format(name, low, high))
    return value


def backup_plan(prefix_mib, free_mib, kept, limit=KEEP_BACKUPS, reserve_mib=RESERVE_MIB):
    """Say whether one more copy of this prefix fits, and what it costs."""
    _whole(prefix_mib, "the prefix size", 1, 1048576)
    _whole(free_mib, "the free space", 0, 4194304)
    _whole(kept, "the number of copies kept", 0, 99)
    _whole(limit, "the copy limit", 1, 99)
    _whole(reserve_mib, "the reserve", 0, 65536)
    need = prefix_mib + reserve_mib
    if kept >= limit:
        return _result(REFUSE,
                       ["{} copies are already kept and the limit is {}".format(kept, limit)],
                       need_mib=need)
    if free_mib < need:
        return _result(REFUSE,
                       ["the copy needs {} MiB plus a {} MiB reserve, and {} MiB is free".format(
                           prefix_mib, reserve_mib, free_mib)],
                       need_mib=need)
    return _result(ALLOW,
                   ["the copy needs {} MiB and leaves {} MiB free".format(
                       prefix_mib, free_mib - need)],
                   need_mib=need, headroom_mib=free_mib - need)


def restore_plan(backup, target, consent_to_replace=False):
    """Say whether a prefix may be put back, and why not when it may not."""
    if not isinstance(backup, dict) or not isinstance(target, dict):
        raise ValueError("the backup and the target must be mappings")
    if backup.get("complete") is False:
        missing = backup.get("missing") or ["some files"]
        return _result(REFUSE, ["the copy is incomplete: {}".format(", ".join(map(str, missing)))])
    if backup.get("complete") is not True:
        return _result(REFUSE, ["the copy was never verified as complete"])
    if target.get("in_use") is True:
        return _result(REFUSE, ["the application is still running on this prefix"])
    if target.get("exists") is True and not consent_to_replace:
        return _result(REFUSE,
                       ["a prefix already exists here; replacing it needs the owner's agreement"])
    steps = ["stop the application if it is running"]
    if target.get("exists") is True:
        steps.append("keep the current prefix as a copy before replacing it")
    steps.append("copy the verified backup into the prefix")
    return _result(ALLOW, ["the copy is complete and nothing is using the prefix"], steps=steps)


def describe(result):
    """Return one short English sentence describing a backup or restore decision."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned decision")
    if result["state"] == ALLOW:
        return "Allowed: {}.".format(result["reasons"][0])
    return "Refused: {}.".format("; ".join(result["reasons"]))
