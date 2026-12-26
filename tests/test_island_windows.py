"""The island adopts a window that comes to rest on it, and lets it go when it closes."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import island_windows as windows  # noqa: E402

ISLAND = (480, 8, 320, 52)


def window(identifier, x=100, y=200, w=800, h=600, title="Editor", visible=True):
    return {"id": identifier, "title": title, "x": x, "y": y, "w": w, "h": h, "visible": visible}


class AdoptionTests(unittest.TestCase):
    def test_title_band_is_the_top_strip(self):
        self.assertEqual(windows.title_band((10, 20, 800, 600)), (10, 20, 800, 32))

    def test_a_window_elsewhere_is_left_alone(self):
        dwell = {}
        self.assertIsNone(windows.candidate([window("1")], ISLAND, dwell, dwell_seconds=0))
        self.assertEqual(dwell, {})

    def test_a_window_resting_on_the_island_is_adopted(self):
        dwell = {}
        resting = window("7", x=500, y=0, w=600, h=400)
        self.assertIsNone(windows.candidate([resting], ISLAND, dwell, dwell_seconds=0.2))
        self.assertIsNone(windows.candidate([resting], ISLAND, dwell, dwell_seconds=0.2),
                          "it must rest there, not pass over")
        import time
        time.sleep(0.25)
        adopted = windows.candidate([resting], ISLAND, dwell, dwell_seconds=0.2)
        self.assertIsNotNone(adopted)
        self.assertEqual(adopted["id"], "7")

    def test_moving_away_resets_the_dwell(self):
        dwell = {}
        resting = window("7", x=500, y=0, w=600, h=400)
        windows.candidate([resting], ISLAND, dwell, dwell_seconds=0.2)
        windows.candidate([window("7", x=500, y=900)], ISLAND, dwell, dwell_seconds=0.2)
        self.assertEqual(dwell, {})

    def test_hidden_windows_are_ignored(self):
        dwell = {}
        hidden = window("9", x=500, y=0, visible=False)
        self.assertIsNone(windows.candidate([hidden], ISLAND, dwell, dwell_seconds=0))

    def test_closing_is_detected(self):
        self.assertTrue(windows.still_open("7", [window("7")]))
        self.assertFalse(windows.still_open("7", [window("8")]))

    def test_the_companion_perches_on_the_window_it_stands_on(self):
        editor = window("1", x=100, y=200, w=800, h=600)
        spot = windows.perch([editor], (400, 700, 96, 96))
        self.assertIsNotNone(spot)
        self.assertEqual(spot[0], 400)
        self.assertEqual(spot[1], 200 - 96 + windows.PERCH_OVERLAP)

    def test_perching_follows_the_window(self):
        spot_a = windows.perch([window("1", x=100, y=200, w=800, h=600)], (400, 700, 96, 96))
        spot_b = windows.perch([window("1", x=300, y=350, w=800, h=600)], (400, 700, 96, 96))
        self.assertEqual(spot_b[1] - spot_a[1], 150)

    def test_no_window_underneath_means_no_perch(self):
        self.assertIsNone(windows.perch([window("1", x=100, y=200, w=200, h=100)],
                                        (900, 700, 96, 96)))

    def test_perch_never_leaves_the_screen_top(self):
        spot = windows.perch([window("1", x=0, y=0, w=800, h=600)], (400, 10, 96, 96))
        self.assertGreaterEqual(spot[1], 0)

    def test_overlap_is_strict(self):
        self.assertTrue(windows.overlaps((0, 0, 10, 10), (5, 5, 10, 10)))
        self.assertFalse(windows.overlaps((0, 0, 10, 10), (10, 0, 10, 10)))


if __name__ == "__main__":
    unittest.main()
