"""The window's own chrome: a title line, a drag offset, and a wallpaper fit.

Geometry and text only. Nothing here creates a window, reads a file or touches
a page's logic: the shell that owns the window asks these questions.
"""
SEPARATOR = " — "
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def clock_text(moment, arabic=True):
    """A short local clock line: 12-hour, with ص or م, never a frozen string."""
    if not hasattr(moment, "hour") or not hasattr(moment, "minute"):
        raise ValueError("A clock reads a time")
    if type(arabic) is not bool:
        raise ValueError("Arabic digits is yes or no")
    hour = moment.hour % 12 or 12
    text = str(hour) + ":" + str(moment.minute).zfill(2)
    if arabic:
        text = "".join(ARABIC_DIGITS[int(ch)] if ch.isdigit() else ch for ch in text)
    return text + (" ص" if moment.hour < 12 else " م")


def title_for(app_name, page=""):
    """One title line: the app, then the page when there is one."""
    if not isinstance(app_name, str) or not app_name.strip():
        raise ValueError("The app needs a name")
    if not isinstance(page, str):
        raise ValueError("A page is text")
    name = app_name.strip()
    where = page.strip()
    return name + SEPARATOR + where if where else name


def bar_height(height, minimum=40, maximum=72):
    """A title bar that keeps a usable share of a short window."""
    if type(height) is not int or height <= 0:
        raise ValueError("A window height is a positive whole number")
    if type(minimum) is not int or type(maximum) is not int or not 0 < minimum <= maximum:
        raise ValueError("Bar limits are positive whole numbers")
    return max(minimum, min(maximum, height // 12))


def drag_offset(press, move):
    """How far the pointer travelled, so the window can follow it."""
    for point in (press, move):
        if not isinstance(point, tuple) or len(point) != 2:
            raise ValueError("A point is a pair of numbers")
        if not all(isinstance(value, (int, float)) for value in point):
            raise ValueError("A point is a pair of numbers")
    return (move[0] - press[0], move[1] - press[1])


def cover_fit(image, screen):
    """Scale and centre a picture so it covers the window without stretching."""
    for pair, name in ((image, "image"), (screen, "screen")):
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("A " + name + " size is a pair")
        if not all(isinstance(value, int) and value > 0 for value in pair):
            raise ValueError("A " + name + " size is two positive whole numbers")
    image_w, image_h = image
    screen_w, screen_h = screen
    scale = max(screen_w / image_w, screen_h / image_h)
    draw_w = max(1, round(image_w * scale))
    draw_h = max(1, round(image_h * scale))
    return {
        "scale": scale,
        "size": (draw_w, draw_h),
        "offset": ((screen_w - draw_w) // 2, (screen_h - draw_h) // 2),
    }
