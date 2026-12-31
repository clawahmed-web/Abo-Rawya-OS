"""What happens to a downloaded file before the owner opens it.

A browser that opens whatever it downloads is how a machine gets hurt. This module
is the gate in front of that: it looks at the file, decides what it is, and answers
one of four things — open it, ask the owner, send it to the scanner, or refuse —
using a scan verdict when one exists.

The rules, and they are the whole design:

* An executable, a script or an archive is never opened by itself. Without a verdict
  it goes to the scanner; with a bad verdict it is refused; with a good verdict the
  owner is still asked, because a scan is evidence, not permission.
* A document, an image or media is opened by the owner's own choice, and the answer
  says so. Nothing is scanned by force.
* A file whose kind is not known is not guessed at: the owner is asked.
* Nothing here opens, downloads or scans anything. It answers what may happen next.
"""
KINDS = ("document", "image", "media", "archive", "executable", "script", "other")
OPEN = "open"
ASK = "ask"
REVIEW = "review"
REFUSE = "refuse"

_EXTENSIONS = {
    "document": ("pdf", "txt", "md", "csv", "doc", "docx", "odt", "xls", "xlsx", "ods",
                 "ppt", "pptx", "odp", "json", "xml"),
    "image": ("png", "jpg", "jpeg", "gif", "webp", "bmp", "svg", "tiff"),
    "media": ("mp3", "wav", "flac", "ogg", "m4a", "mp4", "mkv", "webm", "avi", "mov"),
    "archive": ("zip", "tar", "gz", "bz2", "xz", "7z", "rar", "iso", "deb", "rpm"),
    "executable": ("exe", "msi", "appimage", "bin", "run", "apk", "dll", "bat", "com"),
    "script": ("sh", "py", "pl", "rb", "js", "ps1", "vbs", "jar"),
}
KIND_OF = {}
for _kind, _extensions in _EXTENSIONS.items():
    for _extension in _extensions:
        KIND_OF[_extension] = _kind

GOOD = "good"
BAD = "bad"

BAD_NAME = "الملف محتاج اسم."
BAD_VERDICT = "نتيجة الفحص لازم تكون good أو bad."
NEEDS_SCAN = "«{}» ملف {}: بيتفحص قبل ما يتفتح، مش بيتفتح لوحده."
REFUSED = "«{}» الفحص قال إنه خطر، فمش هيتفتح."
SCANNED_BUT_ASK = "«{}» الفحص عدّى، بس القرار قرارك إنت."
OPEN_OK = "«{}» ملف {}، وبيتفتح لما تختاره إنت."
ASK_UNKNOWN = "«{}» نوعه مش معروف، فالسؤال قبل أي حاجة."


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_NAME)
    return value.strip()


def extension(name):
    """The extension in lower case, without the dot."""
    cleaned = _name(name)
    if "." not in cleaned.rsplit("/", 1)[-1]:
        return ""
    return cleaned.rsplit(".", 1)[-1].lower()


def kind_of(name):
    """What this file is, as far as its name says."""
    return KIND_OF.get(extension(name), "other")


def _verdict(value):
    if value is None:
        return None
    if not isinstance(value, str) or value.strip().lower() not in (GOOD, BAD):
        raise ValueError(BAD_VERDICT)
    return value.strip().lower()


def decide(name, verdict=None):
    """What the browser should do with this file next."""
    cleaned = _name(name)
    kind = kind_of(cleaned)
    scanned = _verdict(verdict)
    if kind in ("executable", "script", "archive"):
        if scanned == BAD:
            return {"name": cleaned, "kind": kind, "action": REFUSE, "needs_scan": False,
                    "reason": REFUSED.format(cleaned)}
        if scanned is None:
            return {"name": cleaned, "kind": kind, "action": REVIEW, "needs_scan": True,
                    "reason": NEEDS_SCAN.format(cleaned, kind)}
        return {"name": cleaned, "kind": kind, "action": ASK, "needs_scan": False,
                "reason": SCANNED_BUT_ASK.format(cleaned)}
    if kind == "other":
        return {"name": cleaned, "kind": kind, "action": ASK, "needs_scan": False,
                "reason": ASK_UNKNOWN.format(cleaned)}
    return {"name": cleaned, "kind": kind, "action": OPEN, "needs_scan": False,
            "reason": OPEN_OK.format(cleaned, kind)}


def opens_by_itself(answer):
    """True only for a file the owner may open straight away."""
    return isinstance(answer, dict) and answer.get("action") == OPEN


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    return answer["reason"]
