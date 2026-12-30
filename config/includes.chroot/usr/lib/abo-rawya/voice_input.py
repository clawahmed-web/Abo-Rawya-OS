"""What a voice note has to be before it goes to be transcribed.

A voice note leaves the machine in a way a typed question does not: the whole
recording goes to a service, and the owner has to know that before it happens. So
this module answers two questions — may this recording go, and what exactly leaves
when it does — and refuses the recordings that cannot be handled.

Four rules hold:

* Only the formats the service takes are accepted, and anything else is refused by
  name rather than converted in secret.
* Length and size are both checked. A recording longer than the limit is not sent
  cut in half without saying so; the plan says how many seconds may go.
* The disclosure is part of the answer, not a footnote: what leaves, to where, and
  how long it is.
* Nothing here reads audio, converts it or sends it.
"""
ALLOWED = ("audio/wav", "audio/mpeg", "audio/ogg", "audio/mp4", "audio/webm")

MAX_SECONDS = 120
MAX_BYTES = 10 * 1024 * 1024

OK = "ok"
TRIMMED = "trimmed"
REFUSED = "refused"
STATES = (OK, TRIMMED, REFUSED)

BAD_META = "التسجيل محتاج تفاصيله: النوع والحجم والمدة."
BAD_TYPE = "النوع ده مش من التسجيلات اللي بنقبلها."
EMPTY = "التسجيل فاضي."
TOO_LONG = "التسجيل أطول من الحد."
TOO_BIG = "حجم التسجيل أكبر من الحد."


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(what)
    return value.strip()


def _whole(value, what):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(what)
    return value


def details(recording):
    """The facts the answer is built on, checked once."""
    if not isinstance(recording, dict):
        raise ValueError(BAD_META)
    mime = _text(recording.get("mime"), BAD_META).lower()
    size = recording.get("bytes")
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(BAD_META)
    seconds = _whole(recording.get("seconds"), BAD_META)
    return {"mime": mime, "bytes": size, "seconds": seconds,
            "name": recording.get("name") or ""}


def disclosure(recording):
    """What leaves the machine when this recording is transcribed."""
    clean = details(recording)
    return {
        "what": "التسجيل الصوتي كله",
        "where": "خدمة تحويل الكلام لنص",
        "seconds": clean["seconds"],
        "bytes": clean["bytes"],
        "kept": False,
        "line": "هيتبعت {} ({} ثانية، {} بايت) لخدمة تحويل الكلام لنص، ومش هيتحفظ عندنا.".format(
            clean["mime"], clean["seconds"], clean["bytes"]),
    }


def plan(recording):
    """Whether this recording may go, may go after a cut, or may not go."""
    clean = details(recording)
    if clean["mime"] not in ALLOWED:
        return {"state": REFUSED, "send": False, "reason": BAD_TYPE,
                "accepted": list(ALLOWED)}
    if clean["bytes"] == 0:
        return {"state": REFUSED, "send": False, "reason": EMPTY}
    if clean["bytes"] > MAX_BYTES:
        return {"state": REFUSED, "send": False, "reason": TOO_BIG,
                "limit_bytes": MAX_BYTES}
    if clean["seconds"] > MAX_SECONDS:
        return {"state": TRIMMED, "send": True, "keep_seconds": MAX_SECONDS,
                "drop_seconds": clean["seconds"] - MAX_SECONDS,
                "reason": "التسجيل أطول من الحد، فممكن يتبعت أول {} ثانية بس.".format(MAX_SECONDS),
                "mime": clean["mime"]}
    return {"state": OK, "send": True, "keep_seconds": clean["seconds"],
            "reason": "التسجيل جاهز للتحويل.", "mime": clean["mime"]}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in STATES:
        raise ValueError("الإجابة مش معروفة.")
    return answer["reason"]
