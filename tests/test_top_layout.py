"""The top bubble and the companion's home must not sit on each other.

Both windows live at the top centre of the screen. When they shared the same
top margin the bubble landed on the home's title bar. The home now starts below
the bubble's tallest state, at every screen size and every home width the user
can pick.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

from bubble_layout import bubble_rect, home_top_offset  # noqa: E402
from home_layout import home_rect  # noqa: E402

app = QApplication.instance() or QApplication([])

SCREENS = [(1366, 768), (1920, 1080), (2560, 1440)]
WIDTHS = (30, 40, 50, 60, 75)


def _overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


class TopLayoutTests(unittest.TestCase):
    def test_bubble_and_home_never_overlap(self):
        for width, height in SCREENS:
            for percent in WIDTHS:
                for collapsed in (False, True):
                    for expanded in (False, True):
                        with self.subTest(screen=f"{width}x{height}", home=f"{percent}%",
                                          collapsed=collapsed, expanded=expanded):
                            bubble = bubble_rect(0, 0, width, expanded)
                            home = home_rect(0, 0, width, height, percent / 100,
                                             collapsed, home_top_offset())
                            self.assertFalse(_overlap(bubble, home),
                                             f"bubble {bubble} overlaps home {home}")

    def test_home_stays_on_the_screen(self):
        for width, height in SCREENS:
            for percent in WIDTHS:
                for collapsed in (False, True):
                    with self.subTest(screen=f"{width}x{height}", home=f"{percent}%"):
                        x, y, w, h = home_rect(0, 0, width, height, percent / 100,
                                               collapsed, home_top_offset())
                        self.assertGreaterEqual(x, 0)
                        self.assertGreaterEqual(y, 0)
                        self.assertLessEqual(x + w, width)
                        self.assertLessEqual(y + h, height)

    def test_the_gap_below_the_bubble_is_visible(self):
        for width, height in SCREENS:
            bubble = bubble_rect(0, 0, width, True)
            home = home_rect(0, 0, width, height, 0.5, False, home_top_offset())
            self.assertGreaterEqual(home[1] - (bubble[1] + bubble[3]), 8,
                                    "the home is glued to the bubble")

    def test_the_mascot_opens_its_home_at_start(self):
        import mascot
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._dir.name
        self.addCleanup(lambda: os.environ.__setitem__("XDG_CONFIG_HOME", previous)
                        if previous else os.environ.pop("XDG_CONFIG_HOME", None))
        companion = mascot.Mascot()
        try:
            home = mascot.open_home_at_start(companion)
            self.assertIsNotNone(home)
            self.assertTrue(home.isVisible(), "the home did not open at start")
            self.assertIs(companion.home, home)
        finally:
            if companion.home is not None:
                companion.home.close()
            companion.close()
            app.processEvents()


if __name__ == "__main__":
    unittest.main()
