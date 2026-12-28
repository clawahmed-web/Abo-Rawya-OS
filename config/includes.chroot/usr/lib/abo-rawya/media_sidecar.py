"""A player beside the mascot: where it sits, how big it is, and what the mascot does.

The owner asked for a video that plays next to the companion, and for a music mode
where the companion dances. This module answers where the panel goes, which of the
three sizes fits the screen he has, and which motion the mascot plays while the
media runs.

It refuses a size that would cover the mascot or leave the screen, and a mode nobody
defined. It opens no file, plays nothing and draws nothing: the caller paints the
panel it is given.
"""
MODES = ("off", "video", "music")
SIZES = ("small", "medium", "large")
PIXELS = {"small": (480, 270), "medium": (854, 480), "large": (1280, 720)}
MASCOT_WIDTH = 220
MARGIN = 16
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
WATCHING = "curiosity"
DANCING = "chase"
IDLE = "sleep"


def _mode(value):
    if not isinstance(value, str) or value.strip() not in MODES:
        raise ValueError("that is not one of the player modes")
    return value.strip()


def _size(value):
    if not isinstance(value, str) or value.strip() not in SIZES:
        raise ValueError("a panel is small, medium or large")
    return value.strip()


def _screen(width, height):
    for value, what in ((width, "the screen width"), (height, "the screen height")):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("{} is a whole number of pixels".format(what))
        if value <= 0:
            raise ValueError("{} must be more than nothing".format(what))
    return width, height


def panel(size):
    """The width and height of one of the three panel sizes."""
    return PIXELS[_size(size)]


def fits(size, screen_width, screen_height):
    """Whether this panel fits beside the mascot on this screen."""
    width, height = _screen(screen_width, screen_height)
    panel_width, panel_height = panel(size)
    return (panel_width + MASCOT_WIDTH + MARGIN * 3 <= width
            and panel_height + MARGIN * 2 <= height)


def choose(screen_width, screen_height):
    """The largest panel that fits, or nothing when not even the smallest fits."""
    for size in ("large", "medium", "small"):
        if fits(size, screen_width, screen_height):
            return size
    return None


def plan(mode, screen_width, screen_height, size=None):
    """Where the panel sits for this mode, or a refusal that says why it cannot."""
    wanted = _mode(mode)
    width, height = _screen(screen_width, screen_height)
    if wanted == "off":
        return {"state": OK, "mode": wanted, "panel": None,
                "reason": "the player is closed"}
    chosen = _size(size) if size is not None else choose(width, height)
    if chosen is None:
        return {"state": REFUSED, "mode": wanted, "panel": None,
                "reason": "no panel size fits beside the mascot on this screen"}
    if not fits(chosen, width, height):
        return {"state": REFUSED, "mode": wanted, "panel": None,
                "reason": "a {} panel does not fit beside the mascot here".format(chosen)}
    panel_width, panel_height = panel(chosen)
    return {"state": OK, "mode": wanted,
            "panel": {"size": chosen, "side": "right", "width": panel_width,
                      "height": panel_height, "x": width - panel_width - MARGIN,
                      "y": MARGIN},
            "reason": "a {} panel on the right".format(chosen)}


def motion(mode, playing=True):
    """What the mascot does while this mode is running."""
    wanted = _mode(mode)
    if not isinstance(playing, bool):
        raise ValueError("playing is either on or off")
    if wanted == "music":
        return DANCING if playing else IDLE
    if wanted == "video":
        return WATCHING if playing else IDLE
    return IDLE


def beside(panel_result, screen_width):
    """Which side the mascot takes once the panel is placed."""
    width, _ = _screen(screen_width, 1)
    if not isinstance(panel_result, dict) or panel_result.get("state") not in STATES:
        raise ValueError("that is not a returned plan")
    if panel_result["state"] != OK or not panel_result.get("panel"):
        return "center"
    placed = panel_result["panel"]
    return "left" if placed["x"] + placed["width"] > width / 2 else "right"


def describe(result):
    """One short English sentence describing the player."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned plan")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
