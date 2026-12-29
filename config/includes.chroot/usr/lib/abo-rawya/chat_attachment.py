"""A file the owner handed to the chat, turned into one message the model can read.

The chat is text today. A file has to become text before it can be sent, and that
conversion has three risks: a file too big to send, a type the reader cannot open,
and a long document that would eat the whole context. This module handles all three
before anything leaves the machine.

Four rules:

* A type that cannot be read is refused, not guessed at. The list of readable types
  is here, and it is short on purpose.
* A file over the size limit is refused before it is read at all.
* A long document is cut at a stated number of characters, and the cut says how much
  was left out, so nobody thinks they read the whole thing.
* Nothing here opens a file. The caller passes the reader, so a test hands in text
  and no disk is touched.
"""
MAX_BYTES = 2 * 1024 * 1024
MAX_CHARS = 8000
READABLE = (".txt", ".md", ".markdown", ".csv", ".json", ".log", ".py", ".sh", ".yaml", ".yml", ".toml", ".ini")
NOT_READABLE = "النوع ده مش مقروء في الشات دلوقتي."
TOO_BIG = "الملف أكبر من الحد المسموح، فمش هيتقرأ."
EMPTY = "الملف فاضي، فمفيش حاجة تتبعت."
NO_NAME = "الملف مالوش اسم."
CUT = "\n\n[الباقي مقصوص: {} حرف]"


def _suffix(name):
    text = name.strip()
    dot = text.rfind(".")
    return text[dot:].lower() if dot > 0 else ""


def prepare(name, size, read, max_bytes=MAX_BYTES, max_chars=MAX_CHARS):
    """Turn one file into one message, or say why it will not be sent."""
    if not isinstance(name, str) or not name.strip():
        return {"ok": False, "reason": NO_NAME}
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("a size is a whole number")
    if not callable(read):
        raise ValueError("read is the function that returns the file's text")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
        raise ValueError("the size limit is a whole number")
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars <= 0:
        raise ValueError("the character limit is a whole number")
    if _suffix(name) not in READABLE:
        return {"ok": False, "reason": NOT_READABLE, "name": name.strip()}
    if size > max_bytes:
        return {"ok": False, "reason": TOO_BIG, "name": name.strip(), "size": size, "limit": max_bytes}
    try:
        text = read(name)
    except Exception as problem:
        return {"ok": False, "reason": "مش قادر أقرا الملف: {}".format(str(problem)[:120]), "name": name.strip()}
    if not isinstance(text, str):
        return {"ok": False, "reason": "القارئ رجّع حاجة مش نص.", "name": name.strip()}
    if not text.strip():
        return {"ok": False, "reason": EMPTY, "name": name.strip()}
    cut = len(text) > max_chars
    body = text[:max_chars] if cut else text
    if cut:
        body += CUT.format(len(text) - max_chars)
    return {
        "ok": True,
        "name": name.strip(),
        "bytes": size,
        "characters": len(text),
        "truncated": cut,
        "message": {"role": "user", "content": "الملف: {}\n\n{}".format(name.strip(), body)},
    }
