"""What the mascot may notice about the desktop, and what it may never carry.

The mascot follows the cursor, turns to a window, and reacts to whether something is
playing. None of that needs to know what is on the screen, and this module is where
that line is drawn: it takes one observation and says whether the mascot may use it,
and it strips anything that would carry content.

The rules, and they are the whole design:

* A kind of observation is either allowed or refused by name. Screenshots, window
  titles, clipboard, typed text, file contents and audio are refused, and there is no
  configuration that turns them on.
* An allowed kind carries only its declared fields. A cursor observation that also
  arrives with a "text" field is refused, not quietly trimmed, so the caller learns
  that it built the wrong thing.
* The allowed fields are geometry and state only: a position, a rectangle, whether
  something is playing. Nothing that can be read back as content.
* Nothing here reads the desktop. The caller hands in what it has, so a test can hand
  in exactly the case it wants to prove.
"""
CURSOR = "cursor"
WINDOW = "window"
MEDIA = "media"
IDLE = "idle"

ALLOWED = {
    CURSOR: ("x", "y"),
    WINDOW: ("x", "y", "width", "height"),
    MEDIA: ("playing",),
    IDLE: ("seconds",),
}

REFUSED = ("screenshot", "window_title", "clipboard", "typed_text", "file_contents",
           "audio", "url", "notification_text")

OK = "«{}» مسموح، وبيمشي بالحقول اللي اتقالت بس."
REFUSED_LINE = "«{}» مرفوض: الحاجات دي مابتتقراش أصلًا."
EXTRA = "«{}» جاي بحقل زيادة «{}»، فمرفوض بدل ما يتقصّ."
UNKNOWN = "«{}» مش نوع معروف، فمرفوض."
BAD_FIELDS = "الملاحظة محتاجة حقول."
BAD_KIND = "الملاحظة محتاجة نوع."


def _kind(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_KIND)
    return value.strip()


def _fields(value):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(BAD_FIELDS)
    return value


def allowed(kind):
    """Whether this kind of observation may reach the mascot at all."""
    cleaned = _kind(kind)
    return cleaned in ALLOWED


def check(kind, fields=None):
    """Whether this observation may be used, and why not when it may not."""
    cleaned = _kind(kind)
    given = _fields(fields)
    if cleaned in REFUSED:
        return {"kind": cleaned, "allowed": False, "fields": {},
                "reason": REFUSED_LINE.format(cleaned)}
    if cleaned not in ALLOWED:
        return {"kind": cleaned, "allowed": False, "fields": {},
                "reason": UNKNOWN.format(cleaned)}
    declared = ALLOWED[cleaned]
    extra = [name for name in given if name not in declared]
    if extra:
        return {"kind": cleaned, "allowed": False, "fields": {},
                "reason": EXTRA.format(cleaned, extra[0])}
    return {"kind": cleaned, "allowed": True,
            "fields": {name: given[name] for name in declared if name in given},
            "reason": OK.format(cleaned)}


def sanitize(kind, fields=None):
    """The observation with only its declared fields, or a refusal."""
    answer = check(kind, fields)
    if not answer["allowed"]:
        raise ValueError(answer["reason"])
    return answer["fields"]


def describe(answer):
    """One Arabic line for the mascot's settings panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    return answer["reason"]
