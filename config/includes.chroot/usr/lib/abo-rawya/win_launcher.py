"""Windows programs get a launcher on the desktop, not a note in a log.

A `.desktop` entry is a small file with a strict format: one `Name`, one `Exec`,
and no surprises. This module turns the window plans into those entries as text,
refuses the ones that would break the format or overwrite something already
there, and writes nothing itself.
"""
import posixpath
import re

NO_LABEL = "التطبيق محتاج اسم."
LONG_LABEL = "الاسم أطول من ٦٠ حرف."
BAD_LABEL = "الاسم فيه حرف مش مسموح في ملف الإطلاق."
NO_ARGV = "مفيش أمر تشغيل."
BAD_ARGV = "أمر التشغيل لازم يبقى قائمة أوامر."
BAD_PROGRAM = "أول عنصر في الأمر لازم يبقى اسم برنامج، مش مسار مطلق."
BAD_ARGUMENT = "فيه عنصر في الأمر فيه سطر جديد أو حرف مش مسموح."
BAD_ICON = "الأيقونة لازم تبقى اسم أو مسار مطلق من غير «..»."
NOT_A_LIST = "الإدخالات لازم تبقى قائمة."
DUPLICATE = "نفس اسم الملف مستخدم في إدخال تاني."
OVERWRITE = "فيه ملف بنفس الاسم موجود بالفعل."
EMPTY_NAME = "الاسم مش بيطلّع اسم ملف صالح."
READY = "الإدخال جاهز."
DEFAULT_CATEGORIES = "Network;RemoteAccess;"
RESERVED = ("", ".", "..")
FORBIDDEN = ("\n", "\r", "\x00")


def slug(value):
    """A file name that survives a desktop and a shell."""
    if not isinstance(value, str):
        return ""
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return cleaned[:48]


def _label(value):
    if not isinstance(value, str) or not value.strip():
        return None, NO_LABEL
    text = value.strip()
    if len(text) > 60:
        return None, LONG_LABEL
    if text.startswith("=") or any(bad in text for bad in FORBIDDEN):
        return None, BAD_LABEL
    return text, None


def _argv(value):
    if value is None:
        return None, NO_ARGV
    if not isinstance(value, list) or not value:
        return None, BAD_ARGV
    if not all(isinstance(item, str) and item for item in value):
        return None, BAD_ARGV
    program = value[0]
    if program.startswith("/"):
        return None, BAD_PROGRAM
    for item in value:
        if any(bad in item for bad in FORBIDDEN):
            return None, BAD_ARGUMENT
    return list(value), None


def _icon(value):
    if value is None:
        return "", None
    if not isinstance(value, str) or not value.strip():
        return "", None
    text = value.strip()
    if ".." in text.split("/") or any(bad in text for bad in FORBIDDEN):
        return None, BAD_ICON
    if "/" in text and not text.startswith("/"):
        return None, BAD_ICON
    return text, None


def entry(request):
    """One launcher, or the reason it cannot be written."""
    if not isinstance(request, dict):
        raise ValueError("a launcher is a mapping")
    label, problem = _label(request.get("label"))
    if problem:
        return {"ok": False, "reason": problem}
    argv, problem = _argv(request.get("argv"))
    if problem:
        return {"ok": False, "reason": problem}
    icon, problem = _icon(request.get("icon"))
    if problem:
        return {"ok": False, "reason": problem}
    name = slug(label)
    if name in RESERVED:
        return {"ok": False, "reason": EMPTY_NAME}
    if request.get("exists") is True:
        return {"ok": False, "reason": OVERWRITE}
    categories = request.get("categories") or DEFAULT_CATEGORIES
    if not isinstance(categories, str) or any(bad in categories for bad in FORBIDDEN):
        return {"ok": False, "reason": BAD_ARGUMENT}
    return {
        "ok": True,
        "reason": READY,
        "label": label,
        "file": name + ".desktop",
        "argv": argv,
        "icon": icon,
        "categories": categories,
        "comment": request.get("comment") if isinstance(request.get("comment"), str) else "",
    }


def entries(requests):
    """Every launcher, refused as a whole if one cannot be written."""
    if not isinstance(requests, list):
        return {"ok": False, "reason": NOT_A_LIST, "entries": []}
    built = []
    seen = {}
    for request in requests:
        result = entry(request)
        if not result["ok"]:
            return {"ok": False, "reason": result["reason"], "entries": []}
        if result["file"] in seen:
            return {"ok": False, "reason": DUPLICATE, "entries": []}
        seen[result["file"]] = result["label"]
        built.append(result)
    return {"ok": True, "reason": READY, "entries": built}


def _quote(argument):
    if re.search(r"\s", argument) or '"' in argument:
        return '"' + argument.replace('"', '\\"') + '"'
    return argument


def text(item):
    """The .desktop file itself, as text."""
    if not isinstance(item, dict) or not item.get("ok"):
        raise ValueError("a launcher has an outcome")
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        "Name=" + item["label"],
        "Exec=" + " ".join(_quote(argument) for argument in item["argv"]),
        "Terminal=false",
        "Categories=" + item["categories"],
    ]
    if item["icon"]:
        lines.append("Icon=" + item["icon"])
    if item["comment"]:
        lines.append("Comment=" + item["comment"])
    return "\n".join(lines) + "\n"


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a result has an outcome")
    if "entries" in result:
        if not result["ok"]:
            return "مشغّلات ويندوز: مرفوضة — %s" % result["reason"]
        return "مشغّلات ويندوز: %d إدخال." % len(result["entries"])
    if not result["ok"]:
        return "مشغّل ويندوز: مرفوض — %s" % result["reason"]
    return "مشغّل ويندوز: %s ← %s." % (result["label"], result["file"])
