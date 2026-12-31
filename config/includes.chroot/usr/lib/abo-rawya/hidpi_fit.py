"""Whether a window still fits once the scale goes up, before anything is drawn.

`display_scale` picks the scale and the point and icon sizes. What it does not
answer is the question the owner actually cares about: at 150 or 200 percent,
does this window still fit on this screen, or does it get cut.

Four rules hold:

* The check is arithmetic and honest: the window's minimum size at the chosen
  scale against the screen it will be drawn on.
* Three answers, not two: it fits; it fits only with scrolling; it does not fit
  at all and the scale or the window has to change.
* A window that does not fit says how much it overflows, so the answer can be
  acted on rather than just refused.
* Nothing here resizes, draws or saves. It is numbers in, numbers out.
"""
SCALES = (100, 150, 200)
FITS = "fits"
SCROLL = "scroll"
TOO_BIG = "too_big"
STATES = (FITS, SCROLL, TOO_BIG)

BAD_SCREEN = "مقاس الشاشة لازم يكون عرض وارتفاع صحيحين."
BAD_SCALE = "المقاس لازم يكون ١٠٠ أو ١٥٠ أو ٢٠٠."
BAD_WINDOW = "المقاس الأدنى للنافذة لازم يكون عرض وارتفاع صحيحين."
BAD_SLACK = "الهامش لازم يكون رقم مش سالب."


def _size(value, what):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(what)
    width, height = value
    for number in (width, height):
        if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
            raise ValueError(what)
    return width, height


def _scale(value):
    if isinstance(value, bool) or value not in SCALES:
        raise ValueError(BAD_SCALE)
    return value


def needed(minimum, scale):
    """The window's minimum size at this scale, rounded up."""
    width, height = _size(minimum, BAD_WINDOW)
    chosen = _scale(scale)
    return (-(-width * chosen // 100), -(-height * chosen // 100))


def fit(screen, minimum, scale, slack=0):
    """Whether the window fits, fits with scrolling, or does not fit at all."""
    screen_width, screen_height = _size(screen, BAD_SCREEN)
    if isinstance(slack, bool) or not isinstance(slack, int) or slack < 0:
        raise ValueError(BAD_SLACK)
    width, height = needed(minimum, scale)
    overflow_x = max(0, width - (screen_width - slack))
    overflow_y = max(0, height - (screen_height - slack))

    if not overflow_x and not overflow_y:
        state = FITS
    elif width <= screen_width and height <= screen_height:
        state = SCROLL
    else:
        state = TOO_BIG

    return {
        "state": state,
        "scale": scale,
        "needed": [width, height],
        "screen": [screen_width, screen_height],
        "overflow": [overflow_x, overflow_y],
        "fits": state == FITS,
        "line": describe(state, overflow_x, overflow_y),
    }


def best_scale(screen, minimum, slack=0):
    """The largest of the three scales at which the window still fits."""
    for scale in sorted(SCALES, reverse=True):
        if fit(screen, minimum, scale, slack)["fits"]:
            return scale
    return SCALES[0]


def describe(state, overflow_x, overflow_y):
    """One Arabic line for the panel."""
    if state not in STATES:
        raise ValueError("الحالة مش معروفة.")
    if state == FITS:
        return "النافذة بتدخل في الشاشة بالمقاس ده."
    if state == SCROLL:
        return "النافذة بتدخل بس محتاجة سكرول: {} بكسل عرض و{} بكسل ارتفاع.".format(
            overflow_x, overflow_y)
    return "النافذة أكبر من الشاشة: {} بكسل عرض و{} بكسل ارتفاع زيادة.".format(
        overflow_x, overflow_y)
