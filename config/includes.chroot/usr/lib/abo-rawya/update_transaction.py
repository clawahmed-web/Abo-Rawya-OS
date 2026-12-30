"""An update that can be taken back.

A system update that cannot be undone is a gamble with the owner's machine. This
module plans one as a transaction: a verified snapshot first, the package staged
and checked against its manifest, the swap only when everything agrees, and a
rollback that returns to the snapshot if the result is not what was promised.

Five rules hold:

* No snapshot, no update. The snapshot has to be verified and has to belong to the
  version that is running now, or the plan is refused.
* Every file carries its digest. A manifest with one file missing its sha256 is not
  a manifest, it is a wish.
* Space is checked before anything is written, with a reserve left over.
* One update at a time. A second plan while one is running is refused.
* Nothing here writes, downloads or swaps. It answers whether the update may start,
  in what order, and how it goes back.
"""
import re

READY = "ready"
REFUSED = "refused"
STATES = (READY, REFUSED)

RESERVE_MB = 512
SHA256 = re.compile(r"^[0-9a-f]{64}$")
VERSION = re.compile(r"^[0-9]+(\.[0-9]+)*$")

NOT_A_VERSION = "رقم النسخة لازم يكون أرقام بنقط."
NOT_NEWER = "النسخة الهدف مش أحدث من اللي شغالة."
NO_MANIFEST = "المانيفست لازم يكون قايمة ملفات."
BAD_FILE = "كل ملف في المانيفست محتاج مسار وبصمة sha256."
NO_SNAPSHOT = "مفيش لقطة متحققة، والتحديث من غير لقطة مرفوض."
SNAPSHOT_OTHER = "اللقطة مش من النسخة اللي شغالة دلوقتي."
NO_SPACE = "المساحة مش كفاية للتحديث مع الاحتياطي."
ALREADY_RUNNING = "فيه تحديث شغال، ومفيش اتنين في نفس الوقت."
NO_RECORD = "سجل التحديث محتاج نسخة قديمة ولقطة."


def version(text):
    """A version as numbers, so 1.10 is newer than 1.9."""
    if not isinstance(text, str) or not VERSION.match(text.strip()):
        raise ValueError(NOT_A_VERSION)
    return tuple(int(part) for part in text.strip().split("."))


def newer(target, current):
    """Whether the target is a later version than the one running."""
    return version(target) > version(current)


def _manifest(items):
    if not isinstance(items, (list, tuple)) or not items:
        raise ValueError(NO_MANIFEST)
    clean = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError(BAD_FILE)
        path = item.get("path")
        digest = item.get("sha256")
        if not isinstance(path, str) or not path.strip():
            raise ValueError(BAD_FILE)
        if not isinstance(digest, str) or not SHA256.match(digest.strip().lower()):
            raise ValueError(BAD_FILE)
        clean.append({"path": path.strip(), "sha256": digest.strip().lower()})
    return clean


def _snapshot(value):
    """A snapshot as recorded, without judging whether it may be used."""
    if value is None:
        return {"digest": "", "verified": False, "version": None}
    if not isinstance(value, dict):
        raise ValueError(NO_SNAPSHOT)
    digest = value.get("digest")
    clean = ""
    if isinstance(digest, str) and SHA256.match(digest.strip().lower()):
        clean = digest.strip().lower()
    return {"digest": clean, "verified": value.get("verified") is True,
            "version": value.get("version")}


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("{} لازم يبقى رقم صحيح.".format(what))
    if value < 0:
        raise ValueError("{} مش ممكن يكون أقل من صفر.".format(what))
    return value


def steps(target):
    """The order of a safe update, as data."""
    return [
        "خد لقطة متحققة من النسخة الحالية واحفظ بصمتها",
        "نزّل الحزمة في مجلد staging من غير ما تلمس النظام",
        "تحقق من بصمة كل ملف في المانيفست",
        "بدّل الملفات دفعة واحدة بعد ما التحقق ينجح",
        "شغّل فحص بعد التحديث على النسخة {}".format(target),
        "لو الفحص فشل: ارجع للقطة قبل أي حاجة تانية",
    ]


def plan(current, target, manifest, snapshot, free_mb, needed_mb, running=False):
    """Whether this update may start, and the order it runs in."""
    now = version(current)
    next_one = version(target)
    files = _manifest(manifest)
    space = _number(free_mb, "المساحة")
    need = _number(needed_mb, "حجم الحزمة")
    if not isinstance(running, bool):
        raise ValueError("حالة التحديث شغال أو لأ.")
    if running:
        return {"state": REFUSED, "allowed": False, "reason": ALREADY_RUNNING, "steps": []}
    if next_one <= now:
        return {"state": REFUSED, "allowed": False, "reason": NOT_NEWER, "steps": []}
    shot = _snapshot(snapshot)
    if not shot["verified"] or not shot["digest"]:
        return {"state": REFUSED, "allowed": False, "reason": NO_SNAPSHOT, "steps": []}
    if shot["version"] is not None and shot["version"] != current:
        return {"state": REFUSED, "allowed": False, "reason": SNAPSHOT_OTHER, "steps": []}
    if space < need + RESERVE_MB:
        return {"state": REFUSED, "allowed": False, "reason": NO_SPACE, "steps": []}
    return {
        "state": READY,
        "allowed": True,
        "reason": "التحديث من {} لـ{} جاهز.".format(current, target),
        "version": target,
        "from": current,
        "files": len(files),
        "snapshot": shot["digest"],
        "steps": steps(target),
    }


def rollback(record):
    """How to go back to the version that was running before the update."""
    if not isinstance(record, dict):
        raise ValueError(NO_RECORD)
    before = record.get("from")
    after = record.get("to")
    if not isinstance(before, str) or not isinstance(after, str):
        raise ValueError(NO_RECORD)
    shot = _snapshot(record.get("snapshot"))
    if not shot["verified"] or not shot["digest"]:
        return {"state": REFUSED, "allowed": False, "reason": NO_SNAPSHOT, "steps": []}
    if shot["version"] is not None and shot["version"] != before:
        return {"state": REFUSED, "allowed": False, "reason": SNAPSHOT_OTHER, "steps": []}
    return {
        "state": READY,
        "allowed": True,
        "reason": "الرجوع من {} لـ{} من اللقطة.".format(after, before),
        "to": before,
        "snapshot": shot["digest"],
        "steps": [
            "اقفل التطبيقات اللي بتستخدم الملفات المتحدّثة",
            "ارجّع ملفات اللقطة {}".format(shot["digest"][:8]),
            "امسح مجلد staging بعد الرجوع",
            "اتأكد إن النسخة {} شغالة قبل أي محاولة تانية".format(before),
        ],
    }


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in STATES:
        raise ValueError("الإجابة مش معروفة.")
    if answer["state"] == READY:
        return answer["reason"]
    return "مرفوض: {}".format(answer["reason"])
