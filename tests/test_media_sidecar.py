"""A player beside the mascot: a size that fits, a place on the right, and a dance for music."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import media_sidecar as sidecar


class PanelTests(unittest.TestCase):
    def test_each_size_has_a_width_and_a_height(self):
        for size in sidecar.SIZES:
            width, height = sidecar.panel(size)
            self.assertGreater(width, 0)
            self.assertGreater(height, 0)

    def test_a_larger_size_is_wider(self):
        self.assertGreater(sidecar.panel("large")[0], sidecar.panel("medium")[0])

    def test_a_size_nobody_defined_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.panel("huge")


class FitsTests(unittest.TestCase):
    def test_a_small_panel_fits_a_laptop(self):
        self.assertTrue(sidecar.fits("small", 1366, 768))

    def test_a_large_panel_does_not_fit_a_small_screen(self):
        self.assertFalse(sidecar.fits("large", 1366, 768))

    def test_the_mascot_width_is_kept_free(self):
        width = sidecar.panel("medium")[0] + sidecar.MASCOT_WIDTH
        height = sidecar.panel("medium")[1] + sidecar.MARGIN * 2
        self.assertFalse(sidecar.fits("medium", width, height))

    def test_a_screen_of_nothing_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.fits("small", 0, 768)

    def test_a_screen_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.fits("small", "wide", 768)


class ChooseTests(unittest.TestCase):
    def test_a_big_screen_gets_the_large_panel(self):
        self.assertEqual(sidecar.choose(3840, 2160), "large")

    def test_a_full_hd_screen_gets_the_large_panel(self):
        self.assertEqual(sidecar.choose(1920, 1080), "large")

    def test_a_medium_screen_gets_the_medium_panel(self):
        self.assertEqual(sidecar.choose(1280, 720), "medium")

    def test_a_small_screen_gets_the_small_panel(self):
        self.assertEqual(sidecar.choose(1024, 768), "small")

    def test_a_screen_too_small_gets_nothing(self):
        self.assertIsNone(sidecar.choose(700, 600))


class PlanTests(unittest.TestCase):
    def test_the_player_can_be_closed(self):
        self.assertIsNone(sidecar.plan("off", 1920, 1080)["panel"])

    def test_a_video_plan_places_the_panel_on_the_right(self):
        self.assertEqual(sidecar.plan("video", 1920, 1080)["panel"]["side"], "right")

    def test_the_panel_does_not_leave_the_screen(self):
        panel = sidecar.plan("video", 1920, 1080)["panel"]
        self.assertLessEqual(panel["x"] + panel["width"], 1920)

    def test_the_panel_keeps_a_margin_from_the_edge(self):
        panel = sidecar.plan("video", 1920, 1080)["panel"]
        self.assertEqual(1920 - (panel["x"] + panel["width"]), sidecar.MARGIN)

    def test_a_size_that_does_not_fit_is_refused(self):
        self.assertEqual(sidecar.plan("video", 1280, 720, "large")["state"], sidecar.REFUSED)

    def test_a_screen_too_small_for_any_panel_is_refused(self):
        self.assertEqual(sidecar.plan("video", 700, 600)["state"], sidecar.REFUSED)

    def test_the_plan_says_which_size_it_chose(self):
        self.assertIn(sidecar.plan("video", 3840, 2160)["panel"]["size"], sidecar.SIZES)

    def test_a_mode_nobody_defined_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.plan("cinema", 1920, 1080)

    def test_a_refusal_says_nothing_is_placed(self):
        self.assertTrue(sidecar.describe(sidecar.plan("video", 700, 600)).startswith("Nothing changed:"))


class MotionTests(unittest.TestCase):
    def test_music_makes_the_mascot_dance(self):
        self.assertEqual(sidecar.motion("music"), sidecar.DANCING)

    def test_video_makes_the_mascot_curious(self):
        self.assertEqual(sidecar.motion("video"), sidecar.WATCHING)

    def test_closed_media_leaves_the_mascot_still(self):
        self.assertEqual(sidecar.motion("off"), sidecar.IDLE)

    def test_paused_music_stops_the_dance(self):
        self.assertEqual(sidecar.motion("music", playing=False), sidecar.IDLE)

    def test_paused_video_stops_the_watching(self):
        self.assertEqual(sidecar.motion("video", playing=False), sidecar.IDLE)

    def test_playing_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.motion("music", playing="yes")

    def test_a_mode_nobody_defined_has_no_motion(self):
        with self.assertRaises(ValueError):
            sidecar.motion("cinema")


class BesideTests(unittest.TestCase):
    def test_the_mascot_moves_left_when_the_panel_is_on_the_right(self):
        self.assertEqual(sidecar.beside(sidecar.plan("video", 1920, 1080), 1920), "left")

    def test_the_mascot_stays_centered_when_the_player_is_closed(self):
        self.assertEqual(sidecar.beside(sidecar.plan("off", 1920, 1080), 1920), "center")

    def test_a_plan_that_is_not_a_plan_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.beside({"state": "maybe"}, 1920)


class DescribeTests(unittest.TestCase):
    def test_a_place_is_reported(self):
        self.assertTrue(sidecar.describe(sidecar.plan("music", 1920, 1080)).startswith("Done:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            sidecar.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
