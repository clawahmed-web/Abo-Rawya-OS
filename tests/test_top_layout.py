"""The island is the one element at the top of the screen.

It used to be two windows, a bubble and a home underneath it, plus a rule that
kept them apart (`home_top_offset`). The owner asked for a single dynamic
island that holds the companion, so that rule is gone with the second window:
the island carries the mascot, never leaves the screen, and shrinks to a line
while a window is maximized instead of covering that window's title bar.
"""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from bubble_layout import (ISLAND_HEIGHT, SLIM_HEIGHT, island_rect_state,  # noqa: E402
                           island_state, mascot_rect)

SCREENS = [(1366, 768), (1920, 1080), (2560, 1440)]
STATES = ("collapsed", "expanded", "slim")


class IslandGeometryTests(unittest.TestCase):
    def test_island_stays_on_the_screen(self):
        for width, height in SCREENS:
            for state in STATES:
                with self.subTest(screen=f"{width}x{height}", state=state):
                    x, y, w, h = island_rect_state(0, 0, width, state)
                    self.assertGreaterEqual(x, 0)
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(x + w, width)
                    self.assertLessEqual(y + h, height)

    def test_island_is_centred(self):
        for width, _ in SCREENS:
            for state in STATES:
                with self.subTest(screen=width, state=state):
                    x, _, w, _ = island_rect_state(0, 0, width, state)
                    self.assertEqual(x, (width - w) // 2)

    def test_expanding_never_shrinks_the_island(self):
        for width, _ in SCREENS:
            cx, _, cw, ch = island_rect_state(0, 0, width, "collapsed")
            ex, _, ew, eh = island_rect_state(0, 0, width, "expanded")
            self.assertGreaterEqual(ew, cw)
            self.assertGreater(eh, ch)
            self.assertLessEqual(abs(cx - ex), (ew - cw) // 2 + 1)

    def test_slim_is_a_line_at_the_top(self):
        for width, _ in SCREENS:
            x, y, w, h = island_rect_state(0, 0, width, "slim")
            self.assertEqual(y, 0, "the slim island must sit at the very top edge")
            self.assertLessEqual(h, SLIM_HEIGHT)
            self.assertLess(h, ISLAND_HEIGHT)
            self.assertLess(w, width)

    def test_a_narrow_screen_never_gets_a_wider_island(self):
        x, y, w, h = island_rect_state(0, 0, 200, "expanded")
        self.assertLessEqual(w, 200)
        self.assertEqual(x, 0)

    def test_mascot_sits_inside_the_island(self):
        for width, _ in SCREENS:
            for state in ("collapsed", "expanded"):
                for rtl in (False, True):
                    with self.subTest(screen=width, state=state, rtl=rtl):
                        ix, iy, iw, ih = island_rect_state(0, 0, width, state)
                        mx, my, mw, mh = mascot_rect(ix, iy, iw, ih, rtl)
                        self.assertGreaterEqual(mx, ix)
                        self.assertGreaterEqual(my, iy)
                        self.assertLessEqual(mx + mw, ix + iw)
                        self.assertLessEqual(my + mh, iy + ih)
                        self.assertGreater(mw, 0)

    def test_mascot_moves_to_the_right_edge_in_arabic(self):
        ix, iy, iw, ih = island_rect_state(0, 0, 1920, "collapsed")
        left = mascot_rect(ix, iy, iw, ih, False)
        right = mascot_rect(ix, iy, iw, ih, True)
        self.assertLess(left[0], right[0])


class IslandStateTests(unittest.TestCase):
    def test_idle_desktop_keeps_the_pill(self):
        self.assertEqual(island_state(False, False), "collapsed")

    def test_a_maximized_window_makes_it_a_line(self):
        self.assertEqual(island_state(True, False), "slim")

    def test_hovering_always_brings_it_back(self):
        self.assertEqual(island_state(True, True), "expanded")
        self.assertEqual(island_state(False, True), "expanded")

    def test_pinning_keeps_it_open(self):
        self.assertEqual(island_state(True, False, pinned=True), "expanded")
        self.assertEqual(island_state(False, False, pinned=True), "expanded")


class IslandStartTests(unittest.TestCase):
    def setUp(self):
        try:
            from PyQt6.QtWidgets import QApplication
        except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
            raise unittest.SkipTest("PyQt6 is not installed here") from exc
        self.app = QApplication.instance() or QApplication([])

    def test_the_companion_opens_its_island_at_start(self):
        import tempfile
        import mascot

        with tempfile.TemporaryDirectory() as directory:
            previous = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = directory
            self.addCleanup(lambda: os.environ.__setitem__("XDG_CONFIG_HOME", previous)
                            if previous else os.environ.pop("XDG_CONFIG_HOME", None))
            companion = mascot.Mascot()
            try:
                island = mascot.open_home_at_start(companion)
                self.assertIsNotNone(island)
                self.assertTrue(island.isVisible(), "the island did not open at start")
                self.assertIs(companion.home, island)
                self.assertEqual(island.shape, "collapsed")
                self.assertIsNone(companion.standalone_home)
            finally:
                if companion.home is not None:
                    companion.home.close()
                companion.close()
                self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
