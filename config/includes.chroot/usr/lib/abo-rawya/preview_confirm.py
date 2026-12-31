"""A file the owner picked: shown before it is read, asked about before it goes.

The mascot's own file list has three promises to keep, and this module keeps them
as answers that can be tested on their own:

* A preview is metadata only — name, size, kind, when it changed. The contents are
  never part of the answer, so a preview can never become a quiet read.
* Reading needs the owner's yes for that file, through `drop_consent`, so a yes for
  another file or an old one does not count.
* A delete is only offered as recoverable when it really can be: a regular file, on
  the same filesystem as the bin, not already inside it. Where that does not hold,
  the answer says so instead of promising a bin that cannot take it.

Nothing here opens, reads, moves or deletes anything. The facts come from the
caller, and the caller does the work.
"""
import drop_consent

PREVIEW = "preview"
READ = "read"
DELETE = "delete"

KINDS = ("file", "directory", "symlink", "device", "missing", "other")

BAD_INPUT = "الإجراء محتاج بيانات الملف."
BAD_PATH = "المسار «{}» مش مسار صالح."
NOT_A_FILE = "«{}» مش ملف عادي، فمفيش معاينة ولا قراءة."
MISSING = "الملف «{}» مش موجود."
PREVIEW_LINE = "معاينة بالبيانات بس: الاسم والحجم والنوع وتاريخ التغيير. المحتوى ماتقريش."
PREVIEW_REFUSED = "مفيش معاينة لـ«{}»: {}."
READ_NEEDS_YES = "القراءة محتاجة موافقتك على الملف ده بالتحديد."
READ_YES = "القراءة مسموحة بموافقتك على الملف ده."
READ_NOT_FILE = "القراءة اتقفلت: «{}» مش ملف عادي."
DELETE_ASK = "الحذف هيمشي للسلة، وينفع ترجّعه {} يوم."
DELETE_UNSAFE = "مش هقدر أوعدك بالرجوع لـ«{}»: {}."
DELETE_ALREADY = "«{}» أصلاً في السلة، فمفيش حذف تاني."
DELETE_NO_YES = "مفيش حذف: محتاج موافقتك على الملف ده."
DELETE_YES = "هيتشال للسلة، وينفع ترجعه {} يوم."

UNSAFE_DEVICE = "الملف على قرص تاني غير السلة"
UNSAFE_INSIDE = "الملف جوه السلة"
UNSAFE_KIND = "مش ملف عادي"


def _path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_PATH.format(value))
    cleaned = value.strip()
    if not cleaned.startswith("/") or len(cleaned) > drop_consent.MAX_PATH:
        raise ValueError(BAD_PATH.format(value))
    return cleaned


def _facts(value):
    if not isinstance(value, dict):
        raise ValueError(BAD_INPUT)
    path = _path(value.get("path"))
    kind = value.get("kind")
    if kind not in KINDS:
        raise ValueError("نوع الملف لازم يكون واحد من: " + ", ".join(KINDS))
    size = value.get("size")
    if size is not None and (isinstance(size, bool) or not isinstance(size, int) or size < 0):
        raise ValueError("الحجم لازم يكون عدد صحيح مش سالب")
    return {"path": path, "kind": kind, "size": size,
            "changed": value.get("changed"), "device": value.get("device"),
            "trash_device": value.get("trash_device"), "inside_trash": bool(value.get("inside_trash"))}


def preview(facts):
    """What may be shown about this file, and never what is inside it."""
    kept = _facts(facts)
    if kept["kind"] == "missing":
        return _refused(MISSING.format(kept["path"]))
    if kept["kind"] != "file":
        return _refused(NOT_A_FILE.format(kept["path"]))
    shown = {"name": kept["path"].rsplit("/", 1)[-1], "path": kept["path"],
             "size": kept["size"], "changed": kept["changed"]}
    return {"shown": True, "action": PREVIEW, "needs_approval": False,
            "fields": shown, "reason": PREVIEW_LINE}


def read(facts, grant=None, now=None):
    """Whether the contents may be read, with the owner's yes for this file."""
    kept = _facts(facts)
    if kept["kind"] == "missing":
        return {"allowed": False, "action": READ, "needs_approval": True,
                "reason": MISSING.format(kept["path"])}
    if kept["kind"] != "file":
        return {"allowed": False, "action": READ, "needs_approval": True,
                "reason": READ_NOT_FILE.format(kept["path"])}
    if grant is None:
        return {"allowed": False, "action": READ, "needs_approval": True, "reason": READ_NEEDS_YES}
    answer = drop_consent.allowed(grant, READ, kept["path"], now)
    return {"allowed": bool(answer["allowed"]), "action": READ, "needs_approval": True,
            "reason": READ_YES if answer["allowed"] else READ_NEEDS_YES}


def request_delete(facts):
    """What the confirmation must say, or why no bin can be promised."""
    kept = _facts(facts)
    if kept["kind"] == "missing":
        return {"needs_approval": True, "recoverable": False, "recoverable_days": 0,
                "action": DELETE, "reason": MISSING.format(kept["path"])}
    if kept["inside_trash"]:
        return {"needs_approval": True, "recoverable": False, "recoverable_days": 0,
                "action": DELETE, "reason": DELETE_ALREADY.format(kept["path"])}
    unsafe = _unsafe(kept)
    if unsafe:
        return {"needs_approval": True, "recoverable": False, "recoverable_days": 0,
                "action": DELETE, "reason": DELETE_UNSAFE.format(kept["path"], unsafe)}
    return {"needs_approval": True, "recoverable": True,
            "recoverable_days": drop_consent.TRASH_DAYS, "action": DELETE,
            "reason": DELETE_ASK.format(drop_consent.TRASH_DAYS)}


def confirm_delete(facts, grant=None, now=None):
    """Whether the delete may go ahead, and whether it can come back."""
    kept = _facts(facts)
    ask = request_delete(kept)
    if not ask["recoverable"]:
        return {"deleted": False, "to_bin": False, "recoverable_days": 0, "reason": ask["reason"]}
    if grant is None:
        return {"deleted": False, "to_bin": True, "recoverable_days": ask["recoverable_days"],
                "reason": DELETE_NO_YES}
    answer = drop_consent.allowed(grant, DELETE, kept["path"], now)
    if not answer["allowed"]:
        return {"deleted": False, "to_bin": True, "recoverable_days": ask["recoverable_days"],
                "reason": DELETE_NO_YES}
    return {"deleted": True, "to_bin": True, "recoverable_days": ask["recoverable_days"],
            "reason": DELETE_YES.format(ask["recoverable_days"])}


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or "reason" not in result:
        raise ValueError(BAD_INPUT)
    return result["reason"]


def is_recoverable(result):
    """True only for a delete that goes to a bin with a window."""
    return (isinstance(result, dict) and result.get("deleted") is True
            and result.get("to_bin") is True and result.get("recoverable_days", 0) > 0)


def _unsafe(kept):
    if kept["kind"] != "file":
        return UNSAFE_KIND
    device, bin_device = kept["device"], kept["trash_device"]
    if device is not None and bin_device is not None and device != bin_device:
        return UNSAFE_DEVICE
    return ""


def _refused(reason):
    return {"shown": False, "action": PREVIEW, "needs_approval": False, "fields": {}, "reason": reason}
