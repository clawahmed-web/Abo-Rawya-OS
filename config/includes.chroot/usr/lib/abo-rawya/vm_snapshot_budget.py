"""Whether a guest snapshot fits, said in numbers before anything is created.

A snapshot of a running Windows guest keeps growing while the guest writes, and a
host disk that fills up takes the whole machine down with it. The owner's rule is
that the machine never starts something it cannot finish, so this module answers
one question before a snapshot exists: does the host have room for this one, with
a reserve left over, and is the guest still inside the snapshot limit?

It only does arithmetic: it creates nothing, deletes nothing, calls nothing and
reads no disk. The caller passes the numbers it already has.
"""
GIB = 1024 ** 3
MAX_SNAPSHOTS = 4
RESERVE_GIB = 20
MIN_GROWTH_PERCENT = 10
ALLOW = "allow"
REFUSE = "refuse"
STATES = (ALLOW, REFUSE)


def _decision(state, reason, **extra):
    if state not in STATES:
        raise ValueError("unknown decision")
    result = {"state": state, "reason": reason}
    result.update(extra)
    return result


def _whole(value, name, low, high):
    if type(value) is not int:
        raise ValueError("{} must be a whole number of GiB".format(name))
    if not low <= value <= high:
        raise ValueError("{} is outside {}..{}".format(name, low, high))
    return value


def snapshot_decision(disk_gib, used_gib, snapshots, free_gib, reserve_gib=RESERVE_GIB,
                      max_snapshots=MAX_SNAPSHOTS):
    """Say whether one more snapshot of this guest fits on this host."""
    _whole(disk_gib, "the disk size", 64, 512)
    _whole(used_gib, "the used space", 0, disk_gib)
    _whole(snapshots, "the snapshot count", 0, 99)
    _whole(free_gib, "the free space", 0, 100000)
    _whole(reserve_gib, "the reserve", 0, 1000)
    _whole(max_snapshots, "the snapshot limit", 1, 99)
    floor = -(-disk_gib * MIN_GROWTH_PERCENT // 100)
    estimate = max(used_gib, floor)
    need = estimate + reserve_gib
    headroom = free_gib - need
    if snapshots >= max_snapshots:
        return _decision(REFUSE,
                         "the guest already has {} snapshot(s) and the limit is {}".format(
                             snapshots, max_snapshots),
                         estimate_gib=estimate, need_gib=need, headroom_gib=headroom)
    if headroom < 0:
        return _decision(REFUSE,
                         "a snapshot needs about {} GiB plus a {} GiB reserve, and only {} GiB is free".format(
                             estimate, reserve_gib, free_gib),
                         estimate_gib=estimate, need_gib=need, headroom_gib=headroom)
    return _decision(ALLOW,
                     "a snapshot needs about {} GiB plus a {} GiB reserve, leaving {} GiB".format(
                         estimate, reserve_gib, headroom),
                     estimate_gib=estimate, need_gib=need, headroom_gib=headroom)


def describe_decision(result):
    """Return one short English sentence describing a decision."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned decision")
    if result["state"] == ALLOW:
        return "There is room: the snapshot leaves {} GiB free.".format(result.get("headroom_gib", 0))
    return "Refused: {}.".format(result.get("reason", "the numbers do not allow it"))
