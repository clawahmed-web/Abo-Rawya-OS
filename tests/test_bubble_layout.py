"""The top bubble has to stay centred and on screen at every width.

It is the one surface the user sees on every session, and a bar that drifts off
the edge or covers the clock is a daily annoyance, not a rare bug.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import bubble_layout  # noqa: E402


class BubbleLayoutTests(unittest.TestCase):
    def test_the_two_states_have_the_documented_widths(self):
        self.assertEqual(bubble_layout.bubble_width(False), bubble_layout.COMPACT_WIDTH)
        self.assertEqual(bubble_layout.bubble_width(True), bubble_layout.EXPANDED_WIDTH)
        self.assertLess(bubble_layout.COMPACT_WIDTH, bubble_layout.EXPANDED_WIDTH)

    def test_the_bubble_is_centred_on_any_screen_width(self):
        for screen in (1024, 1366, 1920, 2560, 3840):
            for width in (bubble_layout.COMPACT_WIDTH, bubble_layout.EXPANDED_WIDTH):
                with self.subTest(screen=screen, width=width):
                    x, _ = bubble_layout.bubble_position(0, 0, screen, width, 44)
                    left = x
                    right = x + width
                    self.assertGreaterEqual(left, 0)
                    self.assertLessEqual(right, screen)
                    self.assertLessEqual(abs((left + right) // 2 - screen // 2), 1)

    def test_a_second_monitor_is_offset_correctly(self):
        x, _ = bubble_layout.bubble_position(1920, 0, 1920, bubble_layout.COMPACT_WIDTH, 44)
        self.assertGreaterEqual(x, 1920)
        self.assertLessEqual(x + bubble_layout.COMPACT_WIDTH, 3840)

    def test_a_narrow_screen_shrinks_the_bubble_instead_of_overflowing(self):
        width = bubble_layout.bubble_width(True, 320)
        self.assertEqual(width, 320)
        x, _ = bubble_layout.bubble_position(0, 0, 320, width, 44)
        self.assertGreaterEqual(x, 0)
        self.assertLessEqual(x + width, 320)

    def test_the_screen_width_is_optional(self):
        self.assertEqual(bubble_layout.bubble_width(True), bubble_layout.EXPANDED_WIDTH)
        self.assertEqual(bubble_layout.bubble_width(False, None), bubble_layout.COMPACT_WIDTH)

    def test_the_bubble_keeps_its_top_margin(self):
        for margin in (0, 8, 16, 40):
            with self.subTest(margin=margin):
                _, y = bubble_layout.bubble_position(0, 0, 1920, bubble_layout.COMPACT_WIDTH, 44, margin)
                self.assertEqual(y, margin)

    def test_a_screen_offset_is_respected_vertically(self):
        _, y = bubble_layout.bubble_position(0, 200, 1920, bubble_layout.COMPACT_WIDTH, 44, 8)
        self.assertGreaterEqual(y, 200)

    def test_a_zero_width_widget_still_produces_a_usable_geometry(self):
        x, y = bubble_layout.bubble_position(0, 0, 0, 0, 0)
        self.assertGreaterEqual(x, 0)
        self.assertGreaterEqual(y, 0)


if __name__ == "__main__":
    unittest.main()
