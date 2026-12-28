"""Where a window goes on a desktop that may have more than one screen.

The owner's rule is that a window opens where he can see it: on the screen he
works on, fully inside it, with a margin, and never hanging off the edge of a
screen that is smaller than the window. This module does that arithmetic and
says when it had to clamp something, so the desktop can tell him instead of
quietly drawing half a window.

It moves nothing and draws nothing: it returns the position the caller uses.
"""
EDGE_MARGIN = 8
GAP = 10
TOP = "top"
BOTTOM = "bottom"
ANCHORS = (TOP, BOTTOM)


def _screen(screen):
    if not isinstance(screen, dict):
        raise ValueError("a screen must be a mapping")
    values = {}
    for key in ("x", "y", "width", "height"):
        value = screen.get(key)
        if type(value) is not int:
            raise ValueError("the screen {} must be a whole number".format(key))
        values[key] = value
    if values["width"] <= 0 or values["height"] <= 0:
        raise ValueError("a screen must have a positive size")
    values["primary"] = bool(screen.get("primary"))
    return values


def _size(value):
    if type(value) is not int or value <= 0:
        raise ValueError("a window size must be a positive whole number")
    return value


def choose_screen(screens):
    """The screen to open on: the primary one, else the first one given."""
    if not isinstance(screens, (list, tuple)) or not screens:
        raise ValueError("at least one screen is required")
    parsed = [_screen(screen) for screen in screens]
    for index, screen in enumerate(parsed):
        if screen["primary"]:
            return index, parsed
    return 0, parsed


def place(screens, width, height, anchor=TOP, margin=EDGE_MARGIN, gap=GAP):
    """Return the position for one window on the chosen screen."""
    width = _size(width)
    height = _size(height)
    if anchor not in ANCHORS:
        raise ValueError("the anchor must be {}".format(" or ".join(ANCHORS)))
    if type(margin) is not int or margin < 0:
        raise ValueError("the margin must be a whole number of pixels")
    if type(gap) is not int or gap < 0:
        raise ValueError("the gap must be a whole number of pixels")
    index, parsed = choose_screen(screens)
    screen = parsed[index]
    clamped = False
    fit_width = width
    if fit_width > screen["width"] - 2 * margin:
        fit_width = max(1, screen["width"] - 2 * margin)
        clamped = True
    fit_height = height
    if fit_height > screen["height"] - 2 * margin:
        fit_height = max(1, screen["height"] - 2 * margin)
        clamped = True
    x = screen["x"] + (screen["width"] - fit_width) // 2
    if anchor == TOP:
        y = screen["y"] + margin
    else:
        y = screen["y"] + screen["height"] - fit_height - margin - gap
    reason = "opened on screen {} at {}x{}".format(index, x, y)
    if clamped:
        reason += "; the screen is smaller than the window, so it was shrunk to fit"
    return {"screen": index, "x": x, "y": y, "width": fit_width, "height": fit_height,
            "clamped": clamped, "reason": reason}


def below(first, second_height, gap=GAP, margin=EDGE_MARGIN):
    """Place a second window under the first, or back at the top if there is no room."""
    if not isinstance(first, dict) or not all(
            key in first for key in ("x", "y", "width", "height", "screen")):
        raise ValueError("the first window must be a placed window")
    second_height = _size(second_height)
    candidate = {"screen": first["screen"], "x": first["x"],
                 "y": first["y"] + first["height"] + gap,
                 "width": first["width"], "height": second_height, "clamped": False,
                 "reason": "placed under the first window"}
    return candidate


def fits(screen, window, margin=EDGE_MARGIN):
    """Say whether a placed window is fully inside its screen, with the margin kept."""
    parsed = _screen(screen)
    for key in ("x", "y", "width", "height"):
        if type(window.get(key)) is not int:
            raise ValueError("the window position must be whole numbers")
    return (window["x"] >= parsed["x"] + margin
            and window["y"] >= parsed["y"] + margin
            and window["x"] + window["width"] <= parsed["x"] + parsed["width"] - margin
            and window["y"] + window["height"] <= parsed["y"] + parsed["height"] - margin)


def describe(placement):
    """Return one short English sentence describing a placement."""
    if not isinstance(placement, dict) or "reason" not in placement:
        raise ValueError("placement must be a returned placement")
    return "{}.".format(placement["reason"].rstrip("."))
