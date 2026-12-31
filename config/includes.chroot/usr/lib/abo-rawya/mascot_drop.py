"""A file dropped on the mascot: looked at, then asked about, never lost.

The widget already shows the question. This module is the answer behind it, as a
policy that can be tested on its own: a dropped file is previewed, reading it
needs the owner's yes for that file, deleting it always goes to the bin where it
can come back for a while, and a yes for one file never covers another.

Four rules hold:

* The mascot takes files only. Text or a link dropped on it is refused with the
  reason, not quietly treated as a file.
* Reading needs a yes for that path, and the yes goes stale. A yes for another
  file, or an old one, does not count.
* Deleting is a trip to the bin with a recoverable window, never a removal: the
  answer says how long it can come back.
* Nothing here opens, reads, moves or deletes. It says what may happen and what
  the mascot should show while it happens.
"""
import drop_consent

FILE = "file"
TEXT = "text"
LINK = "link"

PREVIEW = "preview"
READ = "read"
DELETE = "delete"

MOOD_PREVIEW = "بيبص على الملف من غير ما يفتحه"
MOOD_READ = "بيقرا الملف بعد ما قلت آه"
MOOD_DELETE = "بيشيل الملف للسلة، وينفع ترجّعه"
MOOD_REFUSED = "واقف مستني قرارك"

BAD_INPUT = "الإفلات محتاج عنصر."
BAD_PATH = "المسار «{}» مش مسار صالح."
NOT_A_FILE = "الشخصية بتاخد ملفات بس، و«{}» مش ملف."
NO_READ_YES = "القراءة محتاجة موافقتك على الملف ده بالتحديد."
READ_YES = "القراءة مسموحة بموافقتك على الملف ده."
DELETE_ASK = "الحذف هيمشي للسلة، وينفع ترجّعه {} يوم."
DELETE_YES = "هيتشال للسلة، وينفع ترجعه {} يوم."
DELETE_NO = "مفيش حذف: محتاج موافقتك على الملف ده."
PREVIEW_ONLY = "الملف هيتعرض بس، ومفيش حاجة اتقريت."


def _path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_PATH.format(value))
    cleaned = value.strip()
    if not cleaned.startswith("/") or len(cleaned) > drop_consent.MAX_PATH:
        raise ValueError(BAD_PATH.format(value))
    return cleaned


def receive(item, grant=None, now=None):
    """What a drop on the mascot means right now."""
    if not isinstance(item, dict):
        raise ValueError(BAD_INPUT)
    kind = item.get("kind")
    if kind != FILE:
        return _answer(False, "refused", False, MOOD_REFUSED,
                       NOT_A_FILE.format(kind if kind else "؟"))
    path = _path(item.get("path"))
    if grant is not None:
        reading = drop_consent.allowed(grant, READ, path, now)
        if reading["allowed"]:
            return _answer(True, "preview_and_read", False, MOOD_READ, READ_YES, path=path)
    return _answer(True, PREVIEW, False, MOOD_PREVIEW, PREVIEW_ONLY, path=path)


def request_delete(path):
    """What the mascot asks before a delete, and what it promises."""
    target = _path(path)
    ask = drop_consent.ask(DELETE, target)
    return {"path": target, "needs_approval": ask["needs_approval"],
            "recoverable_days": drop_consent.TRASH_DAYS,
            "reason": DELETE_ASK.format(drop_consent.TRASH_DAYS)}


def confirm_delete(path, grant=None, now=None):
    """Whether the delete may go ahead, and that it always goes to the bin."""
    target = _path(path)
    if grant is None:
        return {"deleted": False, "to_bin": True, "recoverable_days": drop_consent.TRASH_DAYS,
                "reason": DELETE_NO, "mood": MOOD_REFUSED}
    answer = drop_consent.allowed(grant, DELETE, target, now)
    if not answer["allowed"]:
        return {"deleted": False, "to_bin": True, "recoverable_days": drop_consent.TRASH_DAYS,
                "reason": DELETE_NO, "mood": MOOD_REFUSED}
    return {"deleted": True, "to_bin": True, "recoverable_days": drop_consent.TRASH_DAYS,
            "reason": DELETE_YES.format(drop_consent.TRASH_DAYS), "mood": MOOD_DELETE}


def _answer(accepted, action, needs_approval, mood, reason, path=None):
    body = {"accepted": accepted, "action": action, "needs_approval": needs_approval,
            "mood": mood, "reason": reason}
    if path is not None:
        body["path"] = path
    return body


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or "reason" not in result:
        raise ValueError(BAD_INPUT)
    return result["reason"]


def is_accepted(result):
    """True only for a drop the mascot took."""
    return isinstance(result, dict) and result.get("accepted") is True


def is_recoverable(result):
    """True only for a delete that went to the bin with a window."""
    if not isinstance(result, dict):
        return False
    return result.get("deleted") is True and result.get("to_bin") is True and result.get("recoverable_days", 0) > 0
