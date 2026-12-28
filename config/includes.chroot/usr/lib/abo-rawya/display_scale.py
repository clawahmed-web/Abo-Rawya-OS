"""High dots per inch: the three sizes the owner asked for, and what each one changes.

The owner asked for 100, 150 and 200 percent, a suggestion that fits the screen he
is on, and the choice kept for next time. This module answers those three things.
It reads a screen size and a saved setting, and returns numbers. It does not touch
the desktop, the theme or any file, so a scale that would not fit is refused
before anything is drawn at it.
"""
SCALES = (100, 150, 200)
DEFAULT = 100
BASE_POINT = 10
BASE_ICON = 16
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
SETTING = "scale"


def _scale(value):
    if isinstance(value, bool):
        raise ValueError("a scale is a number, not a yes or no")
    if isinstance(value, str):
        text = value.strip().rstrip("%")
        if not text.isdigit():
            raise ValueError("a scale is a number of percent")
        value = int(text)
    if not isinstance(value, int):
        raise ValueError("a scale is a number of percent")
    if value not in SCALES:
        raise ValueError("{} percent is not one of the three sizes".format(value))
    return value


def clean(settings):
    """The saved scale, or the default when nothing usable was saved."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    try:
        return _scale(settings.get(SETTING))
    except ValueError:
        return DEFAULT


def recommend(width, height):
    """The scale that fits a screen of this many pixels."""
    for value in (width, height):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("a screen size is a whole number of pixels")
        if value <= 0:
            raise ValueError("a screen size must be more than nothing")
    if width >= 3000 and height >= 1600:
        return 200
    if width >= 2000 and height >= 1000:
        return 150
    return DEFAULT


def scaled_point(scale, base=BASE_POINT):
    """A text size in points at this scale, rounded to a whole point."""
    if not isinstance(base, int) or base <= 0:
        raise ValueError("the base size must be a positive whole number")
    return int(round(base * _scale(scale) / 100.0))


def scaled_icon(scale, base=BASE_ICON):
    """An icon size in pixels at this scale, rounded to a whole pixel."""
    if not isinstance(base, int) or base <= 0:
        raise ValueError("the base size must be a positive whole number")
    return int(round(base * _scale(scale) / 100.0))


def set_scale(settings, scale):
    """Change the scale, or say that nothing needs to change."""
    current = clean(settings)
    wanted = _scale(scale)
    if wanted == current:
        return {"state": REFUSED, "scale": current, "previous": current,
                "restart": False, "reason": "already at {} percent".format(current)}
    return {"state": OK, "scale": wanted, "previous": current, "restart": True,
            "reason": "{} percent instead of {} percent".format(wanted, current)}


def remember(settings, scale):
    """The settings with this scale kept in them, ready to be saved by the caller."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    kept = dict(settings)
    kept[SETTING] = _scale(scale)
    return kept


def matches_screen(settings, width, height):
    """Whether the saved scale is the one this screen would be given."""
    return clean(settings) == recommend(width, height)


def describe(result):
    """One short English sentence describing a scale change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
