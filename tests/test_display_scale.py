"""Three sizes, a suggestion that fits the screen, and the choice kept."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from display_scale import (DEFAULT, OK, REFUSED, SCALES, clean, describe, matches_screen,
                           recommend, remember, scaled_icon, scaled_point, set_scale)


class CleanTests(unittest.TestCase):
    def test_nothing_saved_gives_the_default(self):
        self.assertEqual(clean({}), DEFAULT)

    def test_a_saved_scale_is_kept(self):
        self.assertEqual(clean({"scale": 150}), 150)

    def test_a_saved_scale_as_text_is_read(self):
        self.assertEqual(clean({"scale": "200"}), 200)

    def test_a_saved_scale_with_a_percent_sign_is_read(self):
        self.assertEqual(clean({"scale": "150%"}), 150)

    def test_an_unsupported_saved_scale_falls_back(self):
        self.assertEqual(clean({"scale": 125}), DEFAULT)

    def test_junk_falls_back_instead_of_crashing(self):
        self.assertEqual(clean({"scale": "big"}), DEFAULT)

    def test_settings_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            clean(["scale", 150])

    def test_the_default_is_one_of_the_three(self):
        self.assertIn(DEFAULT, SCALES)


class RecommendTests(unittest.TestCase):
    def test_a_phone_sized_screen_stays_small(self):
        self.assertEqual(recommend(1366, 768), 100)

    def test_a_large_laptop_gets_the_middle_size(self):
        self.assertEqual(recommend(2560, 1440), 150)

    def test_a_dense_panel_gets_the_largest_size(self):
        self.assertEqual(recommend(3840, 2160), 200)

    def test_a_wide_but_short_screen_stays_small(self):
        self.assertEqual(recommend(3200, 1080), 150)

    def test_a_zero_size_is_refused(self):
        with self.assertRaises(ValueError):
            recommend(0, 1080)

    def test_a_size_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            recommend("3840", 2160)

    def test_the_suggestion_is_always_one_of_the_three(self):
        for width in (1024, 1920, 2560, 3840):
            self.assertIn(recommend(width, 1080), SCALES)


class SizingTests(unittest.TestCase):
    def test_text_grows_with_the_scale(self):
        self.assertEqual(scaled_point(100), 10)
        self.assertEqual(scaled_point(150), 15)
        self.assertEqual(scaled_point(200), 20)

    def test_icons_grow_with_the_scale(self):
        self.assertEqual(scaled_icon(100), 16)
        self.assertEqual(scaled_icon(200), 32)

    def test_a_size_is_a_whole_number(self):
        self.assertIsInstance(scaled_icon(150), int)

    def test_a_bad_base_size_is_refused(self):
        with self.assertRaises(ValueError):
            scaled_point(100, 0)

    def test_a_scale_that_is_not_one_of_the_three_is_refused(self):
        with self.assertRaises(ValueError):
            scaled_point(125)


class ChangeTests(unittest.TestCase):
    def test_moving_to_a_new_scale_needs_a_restart(self):
        result = set_scale({}, 200)
        self.assertEqual(result["state"], OK)
        self.assertTrue(result["restart"])

    def test_a_change_remembers_where_it_came_from(self):
        result = set_scale({"scale": 150}, 200)
        self.assertEqual(result["previous"], 150)

    def test_the_same_scale_changes_nothing(self):
        result = set_scale({"scale": 150}, 150)
        self.assertEqual(result["state"], REFUSED)
        self.assertFalse(result["restart"])

    def test_a_same_scale_refusal_says_so(self):
        self.assertIn("already", set_scale({"scale": 200}, 200)["reason"])

    def test_an_unsupported_scale_is_refused(self):
        with self.assertRaises(ValueError):
            set_scale({}, 125)

    def test_describe_reports_a_change(self):
        self.assertTrue(describe(set_scale({}, 150)).startswith("Done:"))

    def test_describe_reports_no_change(self):
        self.assertTrue(describe(set_scale({}, 100)).startswith("Nothing changed:"))

    def test_describe_refuses_a_foreign_result(self):
        with self.assertRaises(ValueError):
            describe({"state": "maybe"})


class RememberTests(unittest.TestCase):
    def test_the_choice_is_written_into_the_settings(self):
        self.assertEqual(remember({}, 200)["scale"], 200)

    def test_the_other_settings_are_kept(self):
        kept = remember({"language": "ar", "scale": 100}, 150)
        self.assertEqual(kept["language"], "ar")
        self.assertEqual(kept["scale"], 150)

    def test_the_original_settings_are_not_edited(self):
        original = {"scale": 100}
        remember(original, 200)
        self.assertEqual(original["scale"], 100)

    def test_an_unsupported_choice_is_refused(self):
        with self.assertRaises(ValueError):
            remember({}, 175)

    def test_a_kept_choice_is_read_back(self):
        self.assertEqual(clean(remember({}, 150)), 150)

    def test_a_saved_scale_is_compared_with_the_screen(self):
        self.assertTrue(matches_screen({"scale": 200}, 3840, 2160))
        self.assertFalse(matches_screen({"scale": 100}, 3840, 2160))


if __name__ == "__main__":
    unittest.main()
