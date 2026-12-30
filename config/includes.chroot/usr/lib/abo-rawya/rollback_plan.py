"""What going back to a checkpoint actually means, before anything moves.

The engine writes a checkpoint before it changes anything, so a change can be
undone. This module reads that checkpoint and answers one question: what would
going back cost, and is it safe to do at all. It builds a plan; it moves no
file, deletes nothing and touches no disk.

Four rules hold:

* A file that changed after the checkpoint is not put back behind the owner's
  back. It comes back as needing his word, with what would be lost named.
* A file the change created is removed on the way back; a file the change
  edited is put back; a file the change left alone is not touched.
* Order matters: the plan walks the entries in the reverse of the order they
  were applied, so a folder is emptied before it is put back.
* Nothing outside the checkpoint is in the plan, and a checkpoint with no
  verified digest for an entry cannot restore that entry.
"""
READY = "ready"
NEEDS_WORD = "needs_word"
UNKNOWN = "unknown"
STATES = (READY, NEEDS_WORD, UNKNOWN)

NO_ENTRIES = "الـcheckpoint مفيهوش ولا ملف، فمفيش حاجة ترجع."
BAD_PLAN = "الـcheckpoint محتاج قائمة ملفات."
BAD_ENTRY = "كل بند في الـcheckpoint محتاج مساره."
BAD_CURRENT = "حالة الملفات دلوقتي لازم تكون خريطة بالمسار."

RESTORE = "restore"
REMOVE = "remove"
KEEP = "keep"


def _entries(plan):
    if not isinstance(plan, dict):
        raise ValueError(BAD_PLAN)
    entries = plan.get("entries")
    if not isinstance(entries, (list, tuple)):
        raise ValueError(BAD_PLAN)
    cleaned = []
    for position, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(BAD_ENTRY)
        path = entry.get("path")
        if not isinstance(path, str) or not path.strip():
            raise ValueError(BAD_ENTRY)
        before = entry.get("before")
        after = entry.get("after")
        if before is not None and not isinstance(before, dict):
            raise ValueError(BAD_ENTRY)
        if after is not None and not isinstance(after, dict):
            raise ValueError(BAD_ENTRY)
        cleaned.append({"path": path.strip(), "before": before, "after": after,
                        "position": position})
    if not cleaned:
        raise ValueError(NO_ENTRIES)
    return cleaned


def _current(value):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(BAD_CURRENT)
    for path, digest in value.items():
        if not isinstance(path, str) or not isinstance(digest, (str, type(None))):
            raise ValueError(BAD_CURRENT)
    return value


def _digest(state):
    if not isinstance(state, dict):
        return None
    digest = state.get("sha256")
    return digest if isinstance(digest, str) and digest.strip() else None


def _step(entry, now):
    path = entry["path"]
    before = _digest(entry["before"])
    after = _digest(entry["after"])
    if entry["before"] is None and after is not None:
        return {"path": path, "action": REMOVE, "why": "الملف ده اتعمل بعد الـcheckpoint، فالرجوع بيشيله."}
    if before is None:
        return {"path": path, "action": KEEP, "unknown": True,
                "why": "مفيش بصمة متحققة للملف ده في الـcheckpoint، فمش هينرجّع."}
    if now is not None and after is not None and now != after:
        return {"path": path, "action": KEEP, "conflict": True,
                "why": "الملف اتغيّر بعد الـcheckpoint، والرجوع هيمسح الشغل اللي بعده."}
    return {"path": path, "action": RESTORE, "sha256": before,
            "why": "الملف هيرجع للنسخة اللي قبل التغيير."}


def plan(checkpoint, current=None):
    """What going back to this checkpoint would do, and whether it may."""
    entries = _entries(checkpoint)
    now = _current(current)
    steps = [_step(entry, now.get(entry["path"])) for entry in reversed(entries)]
    unknown = [step["path"] for step in steps if step.get("unknown")]
    conflicts = [step["path"] for step in steps if step.get("conflict")]
    moving = [step for step in steps if step["action"] in (RESTORE, REMOVE)]

    if unknown and not moving:
        state = UNKNOWN
    elif unknown or conflicts:
        state = NEEDS_WORD
    else:
        state = READY

    return {
        "state": state,
        "steps": steps,
        "restore": [step["path"] for step in steps if step["action"] == RESTORE],
        "remove": [step["path"] for step in steps if step["action"] == REMOVE],
        "unknown": unknown,
        "conflicts": conflicts,
        "safe": state == READY,
        "line": describe(state, moving, unknown, conflicts),
    }


def describe(state, moving, unknown, conflicts):
    """One Arabic line for the panel."""
    if state not in STATES:
        raise ValueError("الحالة مش معروفة.")
    if state == READY:
        return "الرجوع جاهز: {} ملف هيتغيّر.".format(len(moving))
    if state == UNKNOWN:
        return "مش معروف إيه اللي هيحصل، فمفيش رجوع من غير كلمة المالك."
    line = "الرجوع محتاج كلمة المالك."
    if conflicts:
        line += " {} ملف اتغيّر بعد الـcheckpoint.".format(len(conflicts))
    if unknown:
        line += " و{} ملف من غير بصمة متحققة.".format(len(unknown))
    return line
