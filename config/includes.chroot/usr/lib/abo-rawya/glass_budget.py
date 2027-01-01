"""How much glass a frame can afford, and how full a screen actually is.

Two numbers the window needs before it paints, kept out of the painting:

* The blur budget. Frost is a real gaussian over the wallpaper behind a panel, and
  it is the most expensive thing the window does. The owner's machine and a
  review box are not the same machine, so the number of panels that get a real
  gaussian per frame is a **setting**, with a ceiling and a floor, not a constant
  buried in the paint code. Panels over the budget are not dropped and not left
  unfrosted-looking-wrong: they get the cheap fallback this frame and a real blur
  on a frame when the budget reaches them.
* The fill ratio. "The screen looks half empty" is a feeling; the share of the
  content area the rows actually cover is a number. It is measured here so a
  report can quote it and a test can hold it.
"""
QUALITIES = ("performance", "balanced", "quality")

# The owner's rule: never more than three blurred layers stacked.
CEILING = 3

PRESETS = {
    "performance": {"layers": 1, "blur": 14},
    "balanced": {"layers": 2, "blur": 20},
    "quality": {"layers": CEILING, "blur": 28},
}


def budget(quality="balanced"):
    """The blur plan for a quality name: how many layers, how wide the gaussian."""
    if quality not in PRESETS:
        raise ValueError("quality is one of " + ", ".join(QUALITIES))
    return dict(PRESETS[quality])


def checked(layers, blur):
    """A budget a caller built by hand, refused if it would stack more than allowed."""
    if type(layers) is not int or type(blur) is not int:
        raise ValueError("layers and blur are whole numbers")
    if layers < 0 or layers > CEILING:
        raise ValueError("blurred layers are between 0 and {}".format(CEILING))
    if blur < 0 or blur > 64:
        raise ValueError("blur radius is between 0 and 64")
    return {"layers": layers, "blur": blur}


def plan(wanted, layers=CEILING):
    """Which of the panels asking for frost get a real blur this frame.

    Returns one entry per panel, in the order asked: `True` for a real gaussian,
    `False` for the cheap fallback. Panels past the budget are never dropped —
    they are the same panel, one frame later.
    """
    if type(layers) is not int or layers < 0 or layers > CEILING:
        raise ValueError("blurred layers are between 0 and {}".format(CEILING))
    if not isinstance(wanted, (list, tuple)):
        raise ValueError("panels are a list")
    if any(type(flag) is not bool for flag in wanted):
        raise ValueError("each panel either wants frost or does not")
    allowed = layers
    out = []
    for flag in wanted:
        if flag and allowed > 0:
            out.append(True)
            allowed -= 1
        else:
            out.append(False)
    return out


def fill_ratio(rows_area, content_area):
    """The share of the content area the rows cover, as a number between 0 and 1.

    A content area of zero is refused rather than answered with a division: a
    screen with no room is a defect, not a fill of zero.
    """
    for value in (rows_area, content_area):
        if type(value) not in (int, float) or value < 0:
            raise ValueError("an area is a non-negative number")
    if content_area == 0:
        raise ValueError("a content area of zero has no fill")
    if rows_area > content_area:
        raise ValueError("rows cannot cover more than the content area")
    return rows_area / content_area


def percent(ratio):
    """The fill as a whole-number percentage, for a report line."""
    if type(ratio) not in (int, float) or not 0 <= ratio <= 1:
        raise ValueError("a ratio is between 0 and 1")
    return int(round(ratio * 100))
