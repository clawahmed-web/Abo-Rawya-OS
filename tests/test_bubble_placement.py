"""The bubble goes on the screen the owner is working on, never in a gap."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import bubble_layout  # noqa: E402
import bubble_placement as placement  # noqa: E402

SIZE = (300, 160)


def two():
    return [
        {"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
        {"name": "big", "size": (2560, 1440), "position": (1920, 0)},
    ]


def gap():
    return [
        {"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
        {"name": "big", "size": (2560, 1440), "position": (2000, 0)},
    ]


class ScreenChoiceTests(unittest.TestCase):
    def test_the_bubble_goes_on_the_cursor_screen(self):
        self.assertEqual(placement.place(two(), SIZE, (2000, 10))["screen"], "big")

    def test_the_bubble_stays_on_the_first_screen_for_a_cursor_there(self):
        self.assertEqual(placement.place(two(), SIZE, (10, 10))["screen"], "laptop")

    def test_without_a_cursor_it_goes_to_the_primary(self):
        self.assertEqual(placement.place(two(), SIZE)["screen"], "laptop")

    def test_a_cursor_in_a_gap_falls_back_to_the_primary(self):
        answer = placement.place(gap(), SIZE, (1950, 10))
        self.assertEqual(answer["screen"], "laptop")
        self.assertTrue(answer["fell_back"])

    def test_a_cursor_on_no_screen_falls_back(self):
        answer = placement.place(two(), SIZE, (10, 5000))
        self.assertTrue(answer["fell_back"])

    def test_the_fallback_says_so(self):
        self.assertIn("laptop", placement.place(gap(), SIZE, (1950, 10))["reason"])


class GeometryTests(unittest.TestCase):
    def test_the_bubble_is_inside_its_screen(self):
        answer = placement.place(two(), SIZE, (2000, 10))
        self.assertGreaterEqual(answer["x"], 1920)
        self.assertLess(answer["x"] + answer["width"], 1920 + 2560)

    def test_the_top_margin_is_kept(self):
        answer = placement.place(two(), SIZE, (2000, 10))
        self.assertEqual(answer["y"], bubble_layout.TOP_MARGIN)

    def test_the_width_is_the_compact_one(self):
        answer = placement.place(two(), SIZE, (10, 10))
        self.assertEqual(answer["width"], bubble_layout.COMPACT_WIDTH)

    def test_a_narrow_screen_clamps_the_width(self):
        narrow = [{"name": "small", "size": (200, 800), "position": (0, 0), "primary": True}]
        self.assertEqual(placement.place(narrow, SIZE)["width"], 200)

    def test_the_height_is_the_one_asked_for(self):
        self.assertEqual(placement.place(two(), SIZE, (10, 10))["height"], 160)

    def test_a_bad_size_is_refused(self):
        with self.assertRaises(ValueError):
            placement.place(two(), (0, 100))

    def test_a_bad_cursor_is_refused(self):
        with self.assertRaises(ValueError):
            placement.place(two(), SIZE, "left")


class MovedTests(unittest.TestCase):
    def test_the_same_place_does_not_move(self):
        first = placement.place(two(), SIZE, (10, 10))
        self.assertFalse(placement.moved(first, dict(first)))

    def test_another_screen_is_a_move(self):
        first = placement.place(two(), SIZE, (10, 10))
        second = placement.place(two(), SIZE, (2000, 10))
        self.assertTrue(placement.moved(first, second))

    def test_the_same_screen_does_not_move_when_the_cursor_moves_inside_it(self):
        first = placement.place(two(), SIZE, (10, 10))
        second = placement.place(two(), SIZE, (500, 400))
        self.assertFalse(placement.moved(first, second))

    def test_a_comparison_needs_two_answers(self):
        with self.assertRaises(ValueError):
            placement.moved({}, "place")


class LayoutTests(unittest.TestCase):
    def test_a_broken_layout_is_refused(self):
        with self.assertRaises(ValueError):
            placement.place([], SIZE)

    def test_a_third_screen_can_take_the_bubble(self):
        three = two() + [{"name": "left", "size": (1280, 1024), "position": (-1280, 0)}]
        self.assertEqual(placement.place(three, SIZE, (-1000, 10))["screen"], "left")

    def test_the_answer_carries_a_line(self):
        self.assertTrue(placement.place(two(), SIZE)["reason"].strip())


if __name__ == "__main__":
    unittest.main()
