"""Reading a file for the engine: kind and size first, contents only with a yes.

The owner drops a file and asks about it. This module answers three things in
order, and stops at each one until it is allowed to go on:

1. What kind of file is it, and how big? That answer carries no contents.
2. May its contents be read? Only after the owner says yes to that exact file.
3. What goes to the engine? A short header with the name and size, then the text,
   capped, with the truncation stated rather than hidden.

Only plain text kinds are read at all. A PDF, an image or an archive is refused
with a plain reason: the engine has no reader for it yet, and pretending
otherwise would send bytes that mean nothing to a model.
"""
import os

TEXT_KINDS = {
    ".txt": "text", ".md": "text", ".rst": "text", ".log": "text",
    ".py": "code", ".js": "code", ".sh": "code", ".css": "code", ".html": "code",
    ".json": "data", ".csv": "data", ".yaml": "data", ".yml": "data", ".toml": "data",
}
MAX_BYTES = 2_000_000
MAX_CHARS = 40_000
PREVIEW_CHARS = 0
NO_CONSENT = "محتاج موافقتك على قراءة الملف ده الأول، ومش هقراه من غيرها."
UNSUPPORTED = "النوع ده من الملفات المحرك مابيقراهش لسه."


def kind_of(name):
    """What kind of file this name is, or nothing when it is not text."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a name is text")
    lowered = name.strip().lower()
    dot = lowered.rfind(".")
    if dot < 0:
        return ""
    return TEXT_KINDS.get(lowered[dot:], "")


def inspect(path):
    """The name, size and kind of a file. No contents, whatever the answer."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError("a path is text")
    full = os.path.expanduser(path.strip())
    if not os.path.isfile(full):
        return {"path": full, "name": os.path.basename(full), "exists": False,
                "kind": "", "bytes": 0, "can_read": False, "reason": "الملف مش موجود."}
    size = os.path.getsize(full)
    kind = kind_of(full)
    if not kind:
        return {"path": full, "name": os.path.basename(full), "exists": True,
                "kind": "", "bytes": size, "can_read": False, "reason": UNSUPPORTED}
    if size > MAX_BYTES:
        return {"path": full, "name": os.path.basename(full), "exists": True,
                "kind": kind, "bytes": size, "can_read": False,
                "reason": "الملف أكبر من الحد، ومش هقراه كله."}
    return {"path": full, "name": os.path.basename(full), "exists": True,
            "kind": kind, "bytes": size, "can_read": True, "reason": ""}


def read(path, consent=False):
    """The text of a file, only after an explicit yes for this exact file."""
    facts = inspect(path)
    if not facts["exists"]:
        return {"ok": False, "reason": "missing", "text": "", "message": facts["reason"]}
    if not facts["can_read"]:
        return {"ok": False, "reason": "unsupported", "text": "", "message": facts["reason"]}
    if not isinstance(consent, bool):
        raise ValueError("consent is on, or it is off")
    if not consent:
        return {"ok": False, "reason": "no_consent", "text": "", "message": NO_CONSENT}
    with open(facts["path"], "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read(MAX_CHARS + 1)
    truncated = len(text) > MAX_CHARS
    if truncated:
        text = text[:MAX_CHARS]
    return {"ok": True, "reason": "read", "text": text, "truncated": truncated,
            "characters": len(text), "name": facts["name"], "bytes": facts["bytes"],
            "message": ""}


def as_message(path, consent=False, question=""):
    """The message the engine receives: the facts, the text, and the question."""
    read_result = read(path, consent=consent)
    if not read_result["ok"]:
        return read_result
    if not isinstance(question, str):
        raise ValueError("a question is text")
    header = "ملف: {} ({})".format(read_result["name"], read_result["bytes"])
    if read_result["truncated"]:
        header += " — أول {} حرف بس".format(MAX_CHARS)
    parts = [header, "", read_result["text"]]
    if question.strip():
        parts.extend(["", "السؤال: " + question.strip()])
    return {"ok": True, "reason": "packed", "text": "\n".join(parts),
            "characters": len("\n".join(parts)), "truncated": read_result["truncated"],
            "name": read_result["name"], "message": ""}


def kinds():
    """Every kind the engine can read, so the panel can say what it accepts."""
    return {"text": sorted(ext for ext, kind in TEXT_KINDS.items() if kind == "text"),
            "code": sorted(ext for ext, kind in TEXT_KINDS.items() if kind == "code"),
            "data": sorted(ext for ext, kind in TEXT_KINDS.items() if kind == "data"),
            "limit_bytes": MAX_BYTES, "limit_chars": MAX_CHARS}
