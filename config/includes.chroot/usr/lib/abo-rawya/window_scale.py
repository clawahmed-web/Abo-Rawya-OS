"""Picking the scale a window can actually take, then applying it.

`window_measure` says what the window needs at each scale. `hidpi_fit` says which of
the three scales still fits the screen. This module is the decision and the one small
change that follows it: the window gets the largest scale that fits, and the font it
gets is that scale of the size it started with.

Rules:

* The base font size is read once and remembered on the window, so switching screens
  twice cannot compound into a huge font.
* A window that does not fit even at 100 percent keeps 100 percent and says how much
  it overflows, rather than shrinking text into something unreadable.
* Nothing is shown, saved or resized beyond the font and the size the measurement
  already asked for.
"""
import hidpi_fit
import window_measure

BASE_ATTRIBUTE = "_abo_base_pixel_size"
BAD_SCREEN = "المقاس محتاج مقاس الشاشة."


def _screen(value):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError(BAD_SCREEN)
    return (int(value[0]), int(value[1]))


def base_pixels(window):
    """The size the window started at, remembered so scaling never compounds."""
    kept = getattr(window, BASE_ATTRIBUTE, None)
    if isinstance(kept, int) and kept > 0:
        return kept
    current = window.font().pixelSize()
    if current <= 0:
        current = window_measure.DEFAULT_PIXELS
    setattr(window, BASE_ATTRIBUTE, current)
    return current


def choose(window, screen, slack=0):
    """The largest scale this window can take on this screen, measured."""
    size = _screen(screen)
    smallest = window_measure.measure(window, hidpi_fit.SCALES[0])
    scale = hidpi_fit.best_scale(size, smallest, slack)
    answer = window_measure.report(window, size, scale, slack)
    return {"scale": scale, "fits": answer["fits"], "needed": answer["needed"],
            "overflow": answer["overflow"], "screen": size,
            "line": window_measure.line(window_measure.audit(window, size, slack))}


def apply(window, screen, slack=0):
    """Give the window the scale it can take, and nothing more."""
    chosen = choose(window, screen, slack)
    font = window.font()
    font.setPixelSize(window_measure.pixels(base_pixels(window), chosen["scale"]))
    window.setFont(font)
    window.setMinimumSize(chosen["needed"][0], chosen["needed"][1])
    chosen["pixels"] = font.pixelSize()
    return chosen


DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def _arabic(number):
    """A number written the way the rest of the Arabic interface writes it."""
    return str(int(number)).translate(DIGITS)


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or "scale" not in result:
        raise ValueError(BAD_SCREEN)
    if result["fits"]:
        return "النافذة ماشية على {}٪ من غير قص.".format(_arabic(result["scale"]))
    return "أصغر مقاس كمان مش داخل: محتاج {} بكسل زيادة.".format(
        _arabic(result["overflow"][0] or result["overflow"][1]))
