"""A full restore is the one operation that can leave a machine with nothing.

The file restore can already plan and apply a verified file set. What it cannot
decide is whether a whole-system restore is allowed to start at all: that needs
recovery media, a verified snapshot, room to work, and a person who typed the
right word. This module is that gate, and it writes nothing itself.
"""
import re

NO_TARGET = "هدف الاستعادة ناقص."
BAD_TARGET = "الهدف لازم يبقى system أو files."
NO_SNAPSHOT = "مفيش لقطة محددة."
UNVERIFIED = "اللقطة مش متحققة — البصمة أو المانيفست مش مطابق."
NO_DIGEST = "بصمة اللقطة ناقصة."
NO_MEDIA = "الاستعادة الكاملة محتاجة وسيط إقلاع متحقق منه."
MEDIA_UNVERIFIED = "وسيط الإقلاع مش متحقق منه."
NO_SPACE = "المساحة الفاضية مش كفاية للاستعادة."
BUSY = "فيه استعادة شغالة بالفعل."
NO_CONFIRM = "الاستعادة محتاجة تأكيد مكتوب."
WRONG_CONFIRM = "كلمة التأكيد غلط."
READY = "الاستعادة مسموحة."
MIN_FREE_GB = 8
TARGETS = ("system", "files")
SHA = re.compile(r"^[0-9A-Fa-f]{8,64}$")


def _target(request):
    target = request.get("target")
    if not isinstance(target, str) or not target.strip():
        return None, NO_TARGET
    target = target.strip().lower()
    if target not in TARGETS:
        return None, BAD_TARGET
    return target, None


def word(digest):
    """The word a person has to type: the first eight characters of the digest."""
    if not isinstance(digest, str) or not SHA.match(digest.strip()):
        return None
    return digest.strip().lower()[:8]


def gate(request):
    """Whether a restore may start, and the reason it may not."""
    if not isinstance(request, dict):
        raise ValueError("a request is a mapping")
    target, problem = _target(request)
    if problem:
        return {"ok": False, "reason": problem}
    if request.get("in_progress"):
        return {"ok": False, "reason": BUSY}

    snapshot = request.get("snapshot")
    if not isinstance(snapshot, dict):
        return {"ok": False, "reason": NO_SNAPSHOT}
    digest = snapshot.get("digest")
    if not isinstance(digest, str) or not SHA.match(digest.strip()):
        return {"ok": False, "reason": NO_DIGEST}
    if snapshot.get("verified") is not True:
        return {"ok": False, "reason": UNVERIFIED}
    expected = word(digest)

    if target == "system":
        media = request.get("media")
        if not isinstance(media, dict) or not media.get("kind"):
            return {"ok": False, "reason": NO_MEDIA}
        if media.get("verified") is not True:
            return {"ok": False, "reason": MEDIA_UNVERIFIED}

    free = request.get("free_gb")
    if isinstance(free, bool) or not isinstance(free, (int, float)) or free < MIN_FREE_GB:
        return {"ok": False, "reason": NO_SPACE}

    confirm = request.get("confirm")
    if not isinstance(confirm, str) or not confirm.strip():
        return {"ok": False, "reason": NO_CONFIRM}
    if confirm.strip().lower() != expected:
        return {"ok": False, "reason": WRONG_CONFIRM}

    return {
        "ok": True,
        "reason": READY,
        "target": target,
        "digest": digest.strip().lower(),
        "word": expected,
        "steps": steps(target, snapshot),
    }


def steps(target, snapshot):
    """The order a restore runs in, as data. Nothing runs here."""
    if not isinstance(snapshot, dict):
        raise ValueError("a snapshot is a mapping")
    path = snapshot.get("path") or ""
    if target == "files":
        return [
            ["verify", path],
            ["plan", path],
            ["apply", path],
            ["check", path],
        ]
    return [
        ["boot-media", "verified"],
        ["mount", "target", "read-write"],
        ["verify", path],
        ["restore", path, "target"],
        ["fsck", "target"],
        ["reboot", "target"],
    ]


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a result has an outcome")
    if not result["ok"]:
        return "استعادة: مرفوضة — %s" % result["reason"]
    return "استعادة: مسموحة (%s)، %d خطوة، الكلمة «%s»." % (
        result["target"], len(result["steps"]), result["word"])
