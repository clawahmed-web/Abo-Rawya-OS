"""Whether a guest snapshot fits on the host, and what to prune if it does not.

A snapshot of a guest disk grows as the guest writes, and the host is the laptop's own
disk. This module answers the question before the snapshot is taken: does it fit with
the reserve kept back, and if not, which older snapshots could go to make room.

The rules, and they are the whole design:

* The host keeps a reserve. A snapshot that would leave the machine without one is not
  a snapshot that fits, however much room it technically needs.
* The newest verified snapshot is never a prune candidate. It is the way back, and a
  plan that removes the way back to make room for a new snapshot is not a plan.
* A snapshot that was never verified is pruned first. It cannot restore anything, so it
  is the cheapest thing to give up.
* When pruning cannot free enough, the answer is a refusal with the shortfall named,
  not a smaller snapshot taken quietly.
* The reserve and the snapshot limit are not this module's numbers. They come from
  `vm_snapshot_budget`, which answers the same fit question for the owner, so the two
  modules can never disagree about how much has to be left on the disk.
* Nothing here deletes, creates or reads a disk. It answers, and the owner decides.
"""
import vm_snapshot_budget as budget

RESERVE_GIB = budget.RESERVE_GIB
MAX_SNAPSHOTS = budget.MAX_SNAPSHOTS

CREATE = "create"
PRUNE_THEN_CREATE = "prune_then_create"
REFUSE = "refuse"

BAD_NUMBER = "المساحة لازم تكون جيجابايت صحيحة مش سالبة."
BAD_SNAPSHOT = "اللقطة محتاجة اسم وحجم موجب."
BAD_RESERVE = "الحجز لازم يكون جيجابايت صحيحة مش سالبة."

FITS = "فيه مكان: محتاج {} جيجا وفيه {}."
PRUNE = "محتاج {} جيجا: يتشال {} لجات قبل اللقطة الجديدة."
SHORT = "مش هيكفي حتى بعد المسح: ناقص {} جيجا."
AT_LIMIT = "الضيف عنده {} لقطة والحد {}، فاللقطة الجديدة مش هتتاخد."


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(what)
    return value


def _snapshot(raw):
    if not isinstance(raw, dict):
        raise ValueError(BAD_SNAPSHOT)
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(BAD_SNAPSHOT)
    size = raw.get("size_gib")
    if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
        raise ValueError(BAD_SNAPSHOT)
    return {"name": name.strip(), "size_gib": size,
            "verified": bool(raw.get("verified")), "order": raw.get("order")}


def _order(item, index):
    value = item.get("order")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return index


def needed(growth_gib, reserve=RESERVE_GIB):
    """What the new snapshot needs: its growth plus the reserve kept back."""
    counted = _number(growth_gib, BAD_NUMBER)
    held = _number(reserve, BAD_RESERVE)
    return counted + held


def candidates(snapshots):
    """The snapshots that may be pruned, cheapest first, never the newest verified."""
    if not isinstance(snapshots, (list, tuple)):
        raise ValueError(BAD_SNAPSHOT)
    checked = [_snapshot(item) for item in snapshots]
    ordered = sorted(enumerate(checked), key=lambda pair: _order(pair[1], pair[0]))
    verified = [item for _, item in ordered if item["verified"]]
    if not verified:
        return []
    way_back = verified[-1]["name"]
    unverified = [item for _, item in ordered if not item["verified"]]
    older = [item for _, item in ordered if item["verified"] and item["name"] != way_back]
    return unverified + older


def within_limit(snapshots, limit=MAX_SNAPSHOTS):
    """Whether one more snapshot is still allowed at all."""
    if not isinstance(snapshots, (list, tuple)):
        raise ValueError(BAD_SNAPSHOT)
    counted = [_snapshot(item) for item in snapshots]
    return len(counted) < limit


def plan(free_gib, growth_gib, snapshots, reserve=RESERVE_GIB, limit=MAX_SNAPSHOTS):
    """Whether the snapshot fits, what to prune first, or why it cannot be taken."""
    free = _number(free_gib, BAD_NUMBER)
    wanted = needed(growth_gib, reserve)
    if not within_limit(snapshots, limit):
        held = len([_snapshot(item) for item in snapshots])
        return {"action": REFUSE, "needed": wanted, "free": free, "prune": [],
                "shortfall": 0, "reason": AT_LIMIT.format(held, limit)}
    if free >= wanted:
        return {"action": CREATE, "needed": wanted, "free": free, "prune": [],
                "shortfall": 0, "reason": FITS.format(wanted, free)}
    prune = []
    freed = free
    for item in candidates(snapshots):
        prune.append(item["name"])
        freed += item["size_gib"]
        if freed >= wanted:
            return {"action": PRUNE_THEN_CREATE, "needed": wanted, "free": free,
                    "prune": prune, "shortfall": 0,
                    "reason": PRUNE.format(wanted, "، ".join(prune))}
    return {"action": REFUSE, "needed": wanted, "free": free, "prune": prune,
            "shortfall": wanted - freed, "reason": SHORT.format(wanted - freed)}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    return answer["reason"]
