"""A window must open on the right screen, fully visible, and say when it had to shrink."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from desktop_placement import (EDGE_MARGIN, below, choose_screen, describe, fits, place)

ONE = [{"x": 0, "y": 0, "width": 1920, "height": 1080, "primary": True}]
TWO = [{"x": 0, "y": 0, "width": 1366, "height": 768, "primary": False},
       {"x": 1366, "y": 0, "width": 1920, "height": 1080, "primary": True}]


class ScreenTests(unittest.TestCase):
    def test_the_primary_screen_wins(self):
        index, _ = choose_screen(TWO)
        self.assertEqual(index, 1)

    def test_without_a_primary_the_first_is_used(self):
        index, _ = choose_screen([dict(TWO[0]), dict(TWO[1], primary=False)])
        self.assertEqual(index, 0)

    def test_no_screens_is_refused(self):
        with self.assertRaises(ValueError):
            choose_screen([])

    def test_a_screen_without_a_size_is_refused(self):
        with self.assertRaises(ValueError):
            choose_screen([{"x": 0, "y": 0, "width": 0, "height": 100}])


class PlaceTests(unittest.TestCase):
    def test_a_top_window_is_centered_with_the_margin(self):
        placement = place(ONE, 560, 160)
        self.assertEqual(placement["x"], (1920 - 560) // 2)
        self.assertEqual(placement["y"], EDGE_MARGIN)
        self.assertFalse(placement["clamped"])

    def test_a_window_on_the_second_screen_is_offset_by_that_screen(self):
        placement = place(TWO, 560, 160)
        self.assertEqual(placement["screen"], 1)
        self.assertEqual(placement["x"], 1366 + (1920 - 560) // 2)

    def test_a_window_wider_than_the_screen_is_shrunk_and_says_so(self):
        placement = place([{"x": 0, "y": 0, "width": 300, "height": 200, "primary": True}],
                          560, 160)
        self.assertTrue(placement["clamped"])
        self.assertLessEqual(placement["width"], 300 - 2 * EDGE_MARGIN)
        self.assertIn("shrunk", placement["reason"])

    def test_a_bottom_anchor_sits_above_the_bottom_edge(self):
        placement = place(ONE, 300, 100, anchor="bottom", gap=0)
        self.assertEqual(placement["y"], 1080 - 100 - EDGE_MARGIN)

    def test_an_unknown_anchor_is_refused(self):
        with self.assertRaises(ValueError):
            place(ONE, 300, 100, anchor="middle")

    def test_a_zero_size_is_refused(self):
        with self.assertRaises(ValueError):
            place(ONE, 0, 100)

    def test_a_negative_margin_is_refused(self):
        with self.assertRaises(ValueError):
            place(ONE, 300, 100, margin=-1)


class FitTests(unittest.TestCase):
    def test_a_placed_window_is_inside_its_screen(self):
        placement = place(ONE, 560, 160)
        self.assertTrue(fits(ONE[0], placement))

    def test_a_window_hanging_off_the_edge_does_not_fit(self):
        placement = place(ONE, 560, 160)
        placement["x"] = 1900
        self.assertFalse(fits(ONE[0], placement))

    def test_a_shrunk_window_still_fits(self):
        screen = {"x": 0, "y": 0, "width": 300, "height": 200, "primary": True}
        self.assertTrue(fits(screen, place([screen], 900, 700)))


class StackTests(unittest.TestCase):
    def test_the_second_window_goes_below_the_first(self):
        first = place(ONE, 560, 160)
        second = below(first, 300)
        self.assertEqual(second["y"], first["y"] + first["height"] + 10)
        self.assertEqual(second["x"], first["x"])

    def test_a_foreign_first_window_is_refused(self):
        with self.assertRaises(ValueError):
            below({"x": 0}, 100)

    def test_a_zero_height_is_refused(self):
        with self.assertRaises(ValueError):
            below(place(ONE, 300, 100), 0)


class DescribeTests(unittest.TestCase):
    def test_sentence_comes_from_the_reason(self):
        self.assertIn("screen 0", describe(place(ONE, 300, 100)))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"x": 1})


if __name__ == "__main__":
    unittest.main()
