"""What a real window needs at 150 or 200 percent, measured instead of guessed.

`hidpi_fit` answers the arithmetic: given a declared minimum size, does the window
still fit at this scale. This module supplies the part that was missing — the
declared size taken from the widget itself, with the Arabic text actually in it, so
the answer is about the window the owner will see and not about a number someone
typed.

Rules:

* The measurement is the widget's own size hint at that scale, with the font scaled
  first, so a longer Arabic line is measured longer.
* The font is put back the way it was found, even when measuring fails.
* Three answers come back per scale, from `hidpi_fit`, and the line is Arabic.
* Nothing is resized for real, shown, or saved. The widget is measured and left as
  it was apart from the font, which is restored.
"""
import hidpi_fit

DEFAULT_PIXELS = 13
BAD_SCALE = "المقاس لازم يكون ١٠٠ أو ١٥٠ أو ٢٠٠."
BAD_WIDGET = "القياس محتاج نافذة حقيقية."
NO_QT = "قياس النافذة محتاج Qt، والجلسة دي من غيرها."


def _scale(value):
    if isinstance(value, bool) or not isinstance(value, int) or value not in hidpi_fit.SCALES:
        raise ValueError(BAD_SCALE)
    return value


def pixels(base, scale):
    """A font size at this scale, rounded up so text never gets smaller than asked."""
    if isinstance(base, bool) or not isinstance(base, int) or base <= 0:
        raise ValueError("حجم الخط لازم يكون عدد صحيح أكبر من صفر.")
    chosen = _scale(scale)
    return -(-base * chosen // 100)


def measure(widget, scale):
    """The smallest size this widget needs at this scale, in pixels."""
    chosen = _scale(scale)
    font = getattr(widget, "font", None)
    if not callable(font) or not hasattr(widget, "sizeHint"):
        raise ValueError(BAD_WIDGET)
    original = font()
    scaled = original.__class__(original)
    scaled.setPixelSize(pixels(original.pixelSize() if original.pixelSize() > 0 else DEFAULT_PIXELS, chosen))
    widget.setFont(scaled)
    try:
        hint = widget.sizeHint()
        width, height = int(hint.width()), int(hint.height())
    finally:
        widget.setFont(original)
    if width <= 0 or height <= 0:
        raise ValueError(BAD_WIDGET)
    return (width, height)


def report(widget, screen, scale, slack=0):
    """Whether this widget fits that screen at that scale, measured.

    The window is measured once at 100 percent and `hidpi_fit` does the scaling, so a
    size is never multiplied by the scale twice.
    """
    chosen = _scale(scale)
    return hidpi_fit.fit(screen, measure(widget, hidpi_fit.SCALES[0]), chosen, slack)


def audit(widget, screen, slack=0):
    """The three answers the owner cares about, plus the largest scale that fits."""
    results = [report(widget, screen, scale, slack) for scale in hidpi_fit.SCALES]
    return {"scales": results, "best": hidpi_fit.best_scale(screen, measure(widget, hidpi_fit.SCALES[0]), slack)}


def line(results):
    """One Arabic line saying what the smallest and largest scale look like."""
    if not isinstance(results, dict) or "scales" not in results:
        raise ValueError("الملخص محتاج نتيجة قياس.")
    rows = results["scales"]
    worst = rows[-1]
    best = results["best"]
    if worst["fits"]:
        return "النافذة بتدخل لحد ٢٠٠٪ من غير قص."
    return "النافذة بتدخل على {}٪، وعند ٢٠٠٪ محتاجة {} بكسل زيادة.".format(
        best, worst["overflow"][0] or worst["overflow"][1])
