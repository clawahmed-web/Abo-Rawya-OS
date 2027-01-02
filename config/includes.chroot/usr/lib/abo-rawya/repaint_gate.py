"""When to draw a frame: on a change, and never faster than a set rate.

A window that redraws as fast as it can spends the machine's battery to show the
same picture. This gate answers one question — draw now or wait — and it answers
it from two facts only: whether anything changed, and how long ago the last frame
was drawn. A still page draws nothing; a moving one draws at most `max_fps`.

The default is sixty frames a second, which is faster than the eye needs and slow
enough to leave the machine alone. It is a parameter, not a constant, so a slow
machine can ask for less and a benchmark can ask for more.
"""
DEFAULT_MAX_FPS = 60
MIN_FPS = 1
MAX_FPS = 240


def checked_fps(max_fps=DEFAULT_MAX_FPS):
    """A frame rate this gate will accept."""
    if type(max_fps) is not int:
        raise ValueError("a frame rate is a whole number")
    if not MIN_FPS <= max_fps <= MAX_FPS:
        raise ValueError("a frame rate is between {} and {}".format(MIN_FPS, MAX_FPS))
    return max_fps


def frame_interval(max_fps=DEFAULT_MAX_FPS):
    """The shortest time between two frames, in seconds."""
    return 1.0 / checked_fps(max_fps)


class Gate:
    """The decision for one window: draw, or wait for the next frame."""

    def __init__(self, max_fps=DEFAULT_MAX_FPS):
        self.max_fps = checked_fps(max_fps)
        self._dirty = True
        self._last = None
        self.frames = 0
        self.skipped = 0

    def set_rate(self, max_fps):
        """Change the rate the window is allowed to draw at, checked like the first."""
        self.max_fps = checked_fps(max_fps)
        return self.max_fps

    def changed(self):
        """Something in the window changed, so a frame is owed."""
        self._dirty = True

    def due(self, now):
        """True when a frame should be drawn at this moment."""
        if type(now) not in (int, float):
            raise ValueError("a clock reading is a number")
        if not self._dirty:
            self.skipped += 1
            return False
        if self._last is not None and now - self._last < frame_interval(self.max_fps):
            self.skipped += 1
            return False
        return True

    def drew(self, now):
        """Record that a frame was drawn at this moment."""
        if type(now) not in (int, float):
            raise ValueError("a clock reading is a number")
        self._dirty = False
        self._last = now
        self.frames += 1
