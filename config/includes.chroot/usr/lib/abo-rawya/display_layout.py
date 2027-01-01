"""More than one screen: where each one sits, and what the arrangement allows.

`display_scale` picks a scale for one screen and `hidpi_fit` says whether a window
fits on it. This module is the arrangement itself: which screen is primary, where
each one starts, whether two of them overlap, what the whole desktop measures, and
whether a window placed somewhere stays on one screen.

The rules, and they are the whole design:

* One screen, one primary. No primary or two primaries is a broken arrangement, and
  it is refused rather than guessed at.
* Two screens that overlap are refused by name: the desktop would have a region
  drawn twice, and that is a mistake, not a layout.
* A gap between screens is allowed and reported, because a window dragged into it
  would be lost.
* HDR is on only when every screen in the arrangement has it. One screen without it
  makes the same picture look different on each side, so the answer names the ones
  that would spoil it.
* Nothing here reads the hardware, moves a window or saves anything. It is the
  arrangement in, the answers out.
"""
BAD_SCREENS = "التخطيط محتاج شاشة واحدة على الأقل."
BAD_SCREEN = "كل شاشة محتاجة اسم ومقاس موجب وموضع صحيح."
BAD_PRIMARY = "التخطيط محتاج شاشة أساسية واحدة بالظبط: «{}»."
DUPLICATE_NAME = "فيه شاشتين بنفس الاسم «{}»."
OVERLAP = "«{}» و«{}» متراكبين."
GAP = "فيه فراغ بين «{}» و«{}»."
HDR_MIXED = "الـHDR مش هيتفعّل: «{}» مابيدعمهوش."
HDR_ON = "كل الشاشات بتدعم HDR، فالـHDR يتفعّل."
NO_SCREEN = "النقطة دي مش على أي شاشة."


def _size(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(BAD_SCREEN)
    width, height = value
    for number in (width, height):
        if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
            raise ValueError(BAD_SCREEN)
    return int(width), int(height)


def _point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(BAD_SCREEN)
    left, top = value
    for number in (left, top):
        if isinstance(number, bool) or not isinstance(number, int):
            raise ValueError(BAD_SCREEN)
    return int(left), int(top)


def _screen(raw):
    if not isinstance(raw, dict):
        raise ValueError(BAD_SCREEN)
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(BAD_SCREEN)
    width, height = _size(raw.get("size"))
    left, top = _point(raw.get("position", (0, 0)))
    return {"name": name.strip(), "size": (width, height), "position": (left, top),
            "primary": bool(raw.get("primary")), "hdr": bool(raw.get("hdr"))}


def _overlaps(first, second):
    left1, top1 = first["position"]
    width1, height1 = first["size"]
    left2, top2 = second["position"]
    width2, height2 = second["size"]
    return (left1 < left2 + width2 and left2 < left1 + width1 and
            top1 < top2 + height2 and top2 < top1 + height1)


def _touching(first, second):
    left1, top1 = first["position"]
    width1, height1 = first["size"]
    left2, top2 = second["position"]
    width2, height2 = second["size"]
    return (left1 <= left2 + width2 and left2 <= left1 + width1 and
            top1 <= top2 + height2 and top2 <= top1 + height1)


def screens(raw):
    """The arrangement, checked, in the order it was given."""
    if not isinstance(raw, (list, tuple)) or not raw:
        raise ValueError(BAD_SCREENS)
    checked = [_screen(item) for item in raw]
    names = [item["name"] for item in checked]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(DUPLICATE_NAME.format(name))
    primaries = [item for item in checked if item["primary"]]
    if len(primaries) != 1:
        raise ValueError(BAD_PRIMARY.format(len(primaries)))
    for index, first in enumerate(checked):
        for second in checked[index + 1:]:
            if _overlaps(first, second):
                raise ValueError(OVERLAP.format(first["name"], second["name"]))
    return checked


def primary(raw):
    """The name of the screen everything starts from."""
    return [item["name"] for item in screens(raw) if item["primary"]][0]


def bounds(raw):
    """The whole desktop: width and height that hold every screen."""
    checked = screens(raw)
    left = min(item["position"][0] for item in checked)
    top = min(item["position"][1] for item in checked)
    right = max(item["position"][0] + item["size"][0] for item in checked)
    bottom = max(item["position"][1] + item["size"][1] for item in checked)
    return {"left": left, "top": top, "width": right - left, "height": bottom - top}


def gaps(raw):
    """The pairs of screens that do not touch, so nothing may sit between them."""
    checked = screens(raw)
    found = []
    for index, first in enumerate(checked):
        for second in checked[index + 1:]:
            if not _touching(first, second):
                found.append({"first": first["name"], "second": second["name"],
                              "reason": GAP.format(first["name"], second["name"])})
    return found


def screen_at(raw, point):
    """Which screen holds this point, or None when no screen does."""
    left, top = _point(point)
    for item in screens(raw):
        start_left, start_top = item["position"]
        width, height = item["size"]
        if start_left <= left < start_left + width and start_top <= top < start_top + height:
            return item["name"]
    return None


def hdr(raw):
    """Whether HDR may be on for the whole arrangement, and why not."""
    checked = screens(raw)
    missing = [item["name"] for item in checked if not item["hdr"]]
    if missing:
        return {"on": False, "missing": missing, "reason": HDR_MIXED.format("، ".join(missing))}
    return {"on": True, "missing": [], "reason": HDR_ON}


def fits_on_one_screen(raw, size, position=(0, 0)):
    """Whether a window at this position stays inside a single screen."""
    width, height = _size(size)
    left, top = _point(position)
    corners = [(left, top), (left + width - 1, top), (left, top + height - 1),
               (left + width - 1, top + height - 1)]
    names = {screen_at(raw, corner) for corner in corners}
    if None in names:
        return {"fits": False, "screens": [], "reason": NO_SCREEN}
    if len(names) > 1:
        return {"fits": False, "screens": sorted(names),
                "reason": "النافذة بتعدي على أكتر من شاشة."}
    return {"fits": True, "screens": sorted(names), "reason": ""}
