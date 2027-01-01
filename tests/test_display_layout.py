"""Two screens are arranged, or refused by name, but never guessed at."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import display_layout as layout  # noqa: E402


def two(hdr_second=False):
    return [
        {"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True, "hdr": True},
        {"name": "hdmi", "size": (2560, 1440), "position": (1920, 0), "hdr": hdr_second},
    ]


class ScreensTests(unittest.TestCase):
    def test_two_screens_are_kept_in_order(self):
        names = [item["name"] for item in layout.screens(two())]
        self.assertEqual(names, ["laptop", "hdmi"])

    def test_no_screen_is_refused(self):
        with self.assertRaises(ValueError):
            layout.screens([])

    def test_a_screen_needs_a_name(self):
        with self.assertRaises(ValueError):
            layout.screens([{"size": (100, 100), "primary": True}])

    def test_a_screen_needs_a_positive_size(self):
        with self.assertRaises(ValueError):
            layout.screens([{"name": "a", "size": (0, 100), "primary": True}])

    def test_two_screens_with_one_name_are_refused(self):
        with self.assertRaises(ValueError):
            layout.screens([{"name": "a", "size": (10, 10), "position": (0, 0), "primary": True},
                            {"name": "a", "size": (10, 10), "position": (10, 0)}])

    def test_no_primary_is_refused(self):
        with self.assertRaises(ValueError):
            layout.screens([{"name": "a", "size": (10, 10)}])

    def test_two_primaries_are_refused(self):
        with self.assertRaises(ValueError):
            layout.screens([{"name": "a", "size": (10, 10), "primary": True},
                            {"name": "b", "size": (10, 10), "position": (10, 0), "primary": True}])

    def test_the_primary_is_named(self):
        self.assertEqual(layout.primary(two()), "laptop")

    def test_overlapping_screens_are_refused_by_name(self):
        with self.assertRaises(ValueError) as caught:
            layout.screens([{"name": "a", "size": (100, 100), "position": (0, 0), "primary": True},
                            {"name": "b", "size": (100, 100), "position": (50, 50)}])
        self.assertIn("a", str(caught.exception))
        self.assertIn("b", str(caught.exception))

    def test_screens_beside_each_other_do_not_overlap(self):
        self.assertEqual(len(layout.screens(two())), 2)


class BoundsTests(unittest.TestCase):
    def test_the_desktop_holds_both_screens(self):
        self.assertEqual(layout.bounds(two())["width"], 4480)

    def test_the_desktop_height_is_the_tallest_screen(self):
        self.assertEqual(layout.bounds(two())["height"], 1440)

    def test_a_screen_to_the_left_moves_the_origin(self):
        raw = [{"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
               {"name": "left", "size": (1280, 1024), "position": (-1280, 0)}]
        self.assertEqual(layout.bounds(raw)["left"], -1280)
        self.assertEqual(layout.bounds(raw)["width"], 3200)


class GapTests(unittest.TestCase):
    def test_screens_that_touch_have_no_gap(self):
        self.assertEqual(layout.gaps(two()), [])

    def test_a_gap_is_reported_with_both_names(self):
        raw = [{"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
               {"name": "hdmi", "size": (2560, 1440), "position": (2000, 0)}]
        found = layout.gaps(raw)
        self.assertEqual(len(found), 1)
        self.assertIn("hdmi", found[0]["reason"])

    def test_a_gap_does_not_stop_the_arrangement(self):
        raw = [{"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
               {"name": "hdmi", "size": (2560, 1440), "position": (2000, 0)}]
        self.assertEqual(layout.primary(raw), "laptop")


class PointTests(unittest.TestCase):
    def test_a_point_on_the_first_screen(self):
        self.assertEqual(layout.screen_at(two(), (10, 10)), "laptop")

    def test_a_point_on_the_second_screen(self):
        self.assertEqual(layout.screen_at(two(), (2000, 10)), "hdmi")

    def test_a_point_in_a_gap_is_on_no_screen(self):
        raw = [{"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
               {"name": "hdmi", "size": (2560, 1440), "position": (2000, 0)}]
        self.assertIsNone(layout.screen_at(raw, (1950, 10)))

    def test_the_edge_belongs_to_the_screen_it_starts(self):
        self.assertEqual(layout.screen_at(two(), (1920, 0)), "hdmi")


class HdrTests(unittest.TestCase):
    def test_hdr_is_on_when_every_screen_has_it(self):
        self.assertTrue(layout.hdr(two(hdr_second=True))["on"])

    def test_hdr_is_off_when_one_screen_lacks_it(self):
        self.assertFalse(layout.hdr(two())["on"])

    def test_the_screen_without_hdr_is_named(self):
        self.assertEqual(layout.hdr(two())["missing"], ["hdmi"])


class WindowTests(unittest.TestCase):
    def test_a_window_inside_one_screen_fits(self):
        self.assertTrue(layout.fits_on_one_screen(two(), (800, 600), (100, 100))["fits"])

    def test_a_window_across_two_screens_does_not_fit(self):
        answer = layout.fits_on_one_screen(two(), (800, 600), (1800, 100))
        self.assertFalse(answer["fits"])
        self.assertEqual(answer["screens"], ["hdmi", "laptop"])

    def test_a_window_in_a_gap_does_not_fit(self):
        raw = [{"name": "laptop", "size": (1920, 1080), "position": (0, 0), "primary": True},
               {"name": "hdmi", "size": (2560, 1440), "position": (2000, 0)}]
        self.assertFalse(layout.fits_on_one_screen(raw, (200, 200), (1900, 100))["fits"])

    def test_a_window_bigger_than_the_screen_does_not_fit(self):
        self.assertFalse(layout.fits_on_one_screen(two(), (3000, 600), (0, 0))["fits"])


if __name__ == "__main__":
    unittest.main()
