"""What a drop on the island means, before anything is opened.

The owner asked that dropping a file on the mascot never means it is read. The
island holds the same rule and adds a second question: which drop target was
hit, and does that target even take this kind of thing. A file on the task area
is a preview, never a read; a text on the task area is a draft task and needs no
file consent at all; a link only lands on the open target.

Four rules hold:

* A target takes only what it says it takes. Everything else is refused with the
  reason, and nothing is quietly redirected to another target.
* A file is previewed, never read: reading and deleting go through
  `drop_consent`, one answer per action per file, and that answer goes stale.
* A path has to be a path: an empty, relative or over-long path is refused.
* Nothing here opens, reads, moves or deletes a file. It says what the drop
  means and what has to be answered first.
"""
import drop_consent

TEXT = "text"
FILE = "file"
LINK = "link"
KINDS = (TEXT, FILE, LINK)

TASKS = "tasks"
PREVIEW = "preview"
OPEN = "open"

BAD_INPUT = "الإفلات محتاج عنصر."
BAD_KIND = "النوع «{}» مش معروف."
NO_TARGET = "الهدف «{}» مش على الجزيرة."
REFUSED_KIND = "الهدف «{}» مابياخدش «{}»."
BAD_PATH = "المسار «{}» مش مسار صالح."
EMPTY_TEXT = "النص فاضي."
BAD_LINK = "اللينك لازم يبدأ بـhttp أو https."
ACCEPTED_TEXT = "النص بقى مسودة مهمة على الجزيرة، ومفيش ملف اتقري."
ACCEPTED_FILE = "الملف هيتعرض بس؛ القراءة محتاجة موافقتك."
ACCEPTED_FILE_READ = "القراءة مسموحة بموافقتك على الملف ده."
ACCEPTED_LINK = "اللينك هيتفتح في تبويب جديد بعد ما تأكد."

_TARGETS = {
    TASKS: {"label": "المهام", "accepts": (TEXT,)},
    PREVIEW: {"label": "المعاينة", "accepts": (FILE,)},
    OPEN: {"label": "الفتح", "accepts": (LINK,)},
}


def targets():
    """The drop targets on the island, as data."""
    return [dict(_TARGETS[key], id=key) for key in _TARGETS]


def _path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_PATH.format(value))
    cleaned = value.strip()
    if not cleaned.startswith("/") or len(cleaned) > drop_consent.MAX_PATH:
        raise ValueError(BAD_PATH.format(value))
    return cleaned


def receive(target_id, item, grant=None, now=None):
    """What this drop means, and what still has to be answered."""
    if not isinstance(item, dict):
        raise ValueError(BAD_INPUT)
    kind = item.get("kind")
    if kind not in KINDS:
        raise ValueError(BAD_KIND.format(kind))
    if target_id not in _TARGETS:
        return _refused(NO_TARGET.format(target_id))
    if kind not in _TARGETS[target_id]["accepts"]:
        return _refused(REFUSED_KIND.format(_TARGETS[target_id]["label"], kind))
    if kind == TEXT:
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            return _refused(EMPTY_TEXT)
        return {"accepted": True, "target": target_id, "kind": kind, "action": "draft_task",
                "needs_approval": False, "reason": ACCEPTED_TEXT}
    if kind == LINK:
        url = item.get("url")
        if not isinstance(url, str) or not url.strip().lower().startswith(("http://", "https://")):
            return _refused(BAD_LINK)
        return {"accepted": True, "target": target_id, "kind": kind, "action": "open_link",
                "needs_approval": True, "reason": ACCEPTED_LINK}
    path = _path(item.get("path"))
    consent = drop_consent.ask("preview", path)
    if grant is not None:
        reading = drop_consent.allowed(grant, "read", path, now)
        if reading["allowed"]:
            return {"accepted": True, "target": target_id, "kind": kind, "action": "preview_and_read",
                    "needs_approval": False, "path": path, "reason": ACCEPTED_FILE_READ}
    return {"accepted": True, "target": target_id, "kind": kind, "action": "preview",
            "needs_approval": consent["needs_approval"], "path": path, "reason": ACCEPTED_FILE}


def _refused(reason):
    return {"accepted": False, "target": "", "kind": "", "action": "refused",
            "needs_approval": False, "reason": reason}


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or "accepted" not in result:
        raise ValueError(BAD_INPUT)
    return result["reason"]


def is_accepted(result):
    """True only for a drop a target actually took."""
    return isinstance(result, dict) and result.get("accepted") is True


def takes(target_id, kind):
    """Whether a target takes this kind of thing at all."""
    if target_id not in _TARGETS:
        raise ValueError(NO_TARGET.format(target_id))
    if kind not in KINDS:
        raise ValueError(BAD_KIND.format(kind))
    return kind in _TARGETS[target_id]["accepts"]
