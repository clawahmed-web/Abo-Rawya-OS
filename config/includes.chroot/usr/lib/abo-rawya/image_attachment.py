"""What an image has to be before the engine will send it.

The chat takes a picture like it takes a file, with two extra problems: a picture
can be enormous in pixels while looking small in bytes, and a wrong format is not
something the service will accept at all. This module decides, before anything is
read or sent, whether an image may go as it is, may go after a scale, or may not go.

Four rules hold:

* Only the three formats the service takes are accepted. Anything else is refused by
  name, not guessed at.
* The size and the pixels are both checked. Two megabytes of a 12000 pixel wide
  picture is still a picture nobody can send.
* The answer is a plan, not a promise: when a scale is needed the module returns the
  factor and the caller does the resizing.
* Nothing here opens a file, reads a pixel or sends anything.
"""
ALLOWED = ("image/png", "image/jpeg", "image/webp")

MAX_BYTES = 2 * 1024 * 1024
MAX_SIDE = 4096
MAX_PIXELS = 12000000

OK = "ok"
SCALED = "scaled"
REFUSED = "refused"
STATES = (OK, SCALED, REFUSED)

BAD_META = "الصورة محتاجة تفاصيلها: النوع والحجم والأبعاد."
BAD_TYPE = "النوع ده مش من الصور اللي بنقبلها."
EMPTY = "الصورة فاضية."
TOO_BIG = "حجم الصورة أكبر من الحد."
BAD_SIDE = "أبعاد الصورة لازم تكون أرقام صحيحة."
TOO_MANY_PIXELS = "الصورة كبيرة أوي في البكسلات."


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(what)
    return value.strip()


def _whole(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(what)
    if value <= 0:
        raise ValueError(what)
    return value


def details(image):
    """The facts the answer is built on, checked once."""
    if not isinstance(image, dict):
        raise ValueError(BAD_META)
    mime = _text(image.get("mime"), BAD_META).lower()
    size = image.get("bytes")
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(BAD_META)
    width = _whole(image.get("width"), BAD_SIDE)
    height = _whole(image.get("height"), BAD_SIDE)
    return {"mime": mime, "bytes": size, "width": width, "height": height,
            "name": image.get("name") or ""}


def scale_for(width, height):
    """The factor that brings the picture under the side and pixel ceilings."""
    _whole(width, BAD_SIDE)
    _whole(height, BAD_SIDE)
    factor = 1.0
    longest = max(width, height)
    if longest > MAX_SIDE:
        factor = min(factor, float(MAX_SIDE) / longest)
    pixels = width * height
    if pixels > MAX_PIXELS:
        factor = min(factor, (float(MAX_PIXELS) / pixels) ** 0.5)
    return round(factor, 4)


def plan(image):
    """Whether this image may go, may go after a scale, or may not go."""
    clean = details(image)
    if clean["mime"] not in ALLOWED:
        return {"state": REFUSED, "send": False, "reason": BAD_TYPE,
                "accepted": list(ALLOWED)}
    if clean["bytes"] <= 0:
        return {"state": REFUSED, "send": False, "reason": EMPTY}
    if clean["bytes"] > MAX_BYTES:
        return {"state": REFUSED, "send": False, "reason": TOO_BIG,
                "limit_bytes": MAX_BYTES}
    factor = scale_for(clean["width"], clean["height"])
    if factor < 1.0:
        return {"state": SCALED, "send": True, "factor": factor,
                "reason": "الصورة هتتصغّر بنسبة {} قبل الإرسال.".format(factor),
                "width": max(1, int(clean["width"] * factor)),
                "height": max(1, int(clean["height"] * factor)),
                "mime": clean["mime"]}
    return {"state": OK, "send": True, "factor": 1.0, "reason": "الصورة جاهزة زي ما هي.",
            "width": clean["width"], "height": clean["height"], "mime": clean["mime"]}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in STATES:
        raise ValueError("الإجابة مش معروفة.")
    return answer["reason"]
