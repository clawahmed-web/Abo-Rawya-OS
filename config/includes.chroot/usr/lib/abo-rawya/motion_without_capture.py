"""The mascot reads and eats for show, and never takes a copy of anything.

The owner asked for a companion that looks like it is reading a page or eating a
file without ever picking up the contents. This module is that rule: it turns a file
into two facts the mascot may hold (what kind it is, and how big in a coarse
bucket), picks the motion that goes with it, and says plainly that nothing was read.

It refuses to carry the file's name or its contents, and it refuses to promise a
read at all unless a consent for that file was granted first.
"""
KINDS = ("text", "image", "video", "audio", "document", "archive", "other")
EXTENSIONS = {
    "text": (".txt", ".md", ".py", ".sh", ".json", ".csv", ".log"),
    "image": (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"),
    "video": (".mp4", ".mkv", ".webm", ".mov", ".avi"),
    "audio": (".mp3", ".wav", ".flac", ".ogg", ".m4a"),
    "document": (".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".ppt", ".pptx"),
    "archive": (".zip", ".tar", ".gz", ".xz", ".7z", ".rar"),
}
BUCKETS = ("tiny", "small", "medium", "large")
TINY = 1024 * 1024
SMALL = 50 * 1024 * 1024
MEDIUM = 1024 * 1024 * 1024
MOTIONS = {"text": "curiosity", "image": "curiosity", "video": "curiosity",
           "audio": "curiosity", "document": "curiosity", "archive": "eat",
           "other": "eat"}
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)


def kind_of(filename):
    """What kind of thing this is, judged by its ending and nothing else."""
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("a file has a name to judge by")
    text = filename.strip().lower()
    for kind, endings in EXTENSIONS.items():
        if text.endswith(endings):
            return kind
    return "other"


def bucket(size_bytes):
    """How big this is, in one of four coarse sizes."""
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int):
        raise ValueError("a size is a whole number of bytes")
    if size_bytes < 0:
        raise ValueError("a size cannot be below nothing")
    if size_bytes < TINY:
        return "tiny"
    if size_bytes < SMALL:
        return "small"
    if size_bytes < MEDIUM:
        return "medium"
    return "large"


def facts(filename, size_bytes):
    """The only two things the mascot may hold about a file."""
    return {"kind": kind_of(filename), "size": bucket(size_bytes)}


def motion_for(kind):
    """The motion that goes with this kind of file."""
    if not isinstance(kind, str) or kind.strip() not in KINDS:
        raise ValueError("that is not a kind of file the mascot knows")
    return MOTIONS[kind.strip()]


def plan(filename, size_bytes, consent_granted=False):
    """The show the mascot puts on for this file, with what it does and does not read."""
    if not isinstance(consent_granted, bool):
        raise ValueError("a consent is granted, or it is not")
    held = facts(filename, size_bytes)
    return {"state": OK, "motion": motion_for(held["kind"]), "kind": held["kind"],
            "size": held["size"], "reads_content": False, "keeps_name": False,
            "content_consent": consent_granted,
            "reason": "the mascot plays the motion only; nothing is opened"}


def may_read(consent_granted):
    """Whether the mascot may open the contents at all."""
    if not isinstance(consent_granted, bool):
        raise ValueError("a consent is granted, or it is not")
    if consent_granted:
        return {"state": OK, "reads_content": True,
                "reason": "you said yes to reading this file"}
    return {"state": REFUSED, "reads_content": False,
            "reason": "no consent for reading this file, so nothing is opened"}


def describe(result):
    """One short English sentence describing the show."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned plan")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
