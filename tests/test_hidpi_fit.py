"""Whether a window still fits once the scale goes up."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import hidpi_fit as fit

FULL_HD = [1920, 1080]
LAPTOP = [1366, 768]


class NeededTests(unittest.TestCase):
    def test_at_one_hundred_the_size_is_the_size(self):
        self.assertEqual(fit.needed([800, 600], 100), (800, 600))

    def test_at_one_fifty_it_grows(self):
        self.assertEqual(fit.needed([800, 600], 150), (1200, 900))

    def test_at_two_hundred_it_doubles(self):
        self.assertEqual(fit.needed([800, 600], 200), (1600, 1200))

    def test_an_odd_size_rounds_up(self):
        self.assertEqual(fit.needed([801, 601], 150), (1202, 902))

    def test_a_scale_that_is_not_one_of_the_three_is_refused(self):
        with self.assertRaises(ValueError):
            fit.needed([800, 600], 125)

    def test_a_window_that_is_not_two_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            fit.needed([800], 100)

    def test_a_zero_width_is_refused(self):
        with self.assertRaises(ValueError):
            fit.needed([0, 600], 100)


class FitTests(unittest.TestCase):
    def test_a_small_window_on_a_big_screen_fits(self):
        self.assertEqual(fit.fit(FULL_HD, [800, 600], 200)["state"], fit.TOO_BIG)

    def test_a_window_that_fits_says_so(self):
        self.assertEqual(fit.fit(FULL_HD, [800, 600], 100)["state"], fit.FITS)

    def test_the_fitting_answer_marks_fits(self):
        self.assertTrue(fit.fit(FULL_HD, [800, 600], 100)["fits"])

    def test_a_window_taller_than_the_screen_is_too_big(self):
        self.assertEqual(fit.fit(FULL_HD, [800, 600], 200)["state"], fit.TOO_BIG)

    def test_the_overflow_is_given(self):
        answer = fit.fit(FULL_HD, [800, 600], 200)
        self.assertEqual(answer["overflow"], [0, 120])

    def test_the_overflow_line_is_given(self):
        self.assertIn("120", fit.fit(FULL_HD, [800, 600], 200)["line"])

    def test_slack_can_force_a_scroll(self):
        answer = fit.fit(FULL_HD, [800, 500], 200, slack=200)
        self.assertEqual(answer["state"], fit.SCROLL)

    def test_a_window_that_fits_the_screen_with_no_slack(self):
        self.assertEqual(fit.fit(FULL_HD, [800, 500], 200)["state"], fit.FITS)

    def test_a_negative_slack_is_refused(self):
        with self.assertRaises(ValueError):
            fit.fit(FULL_HD, [800, 600], 100, slack=-1)

    def test_a_screen_that_is_not_two_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            fit.fit("1920x1080", [800, 600], 100)

    def test_the_answer_carries_the_scale(self):
        self.assertEqual(fit.fit(FULL_HD, [800, 600], 150)["scale"], 150)

    def test_the_answer_carries_the_screen(self):
        self.assertEqual(fit.fit(LAPTOP, [800, 600], 100)["screen"], LAPTOP)


class BestScaleTests(unittest.TestCase):
    def test_a_big_screen_can_take_two_hundred(self):
        self.assertEqual(fit.best_scale(FULL_HD, [800, 500]), 200)

    def test_a_laptop_falls_back_to_one_hundred(self):
        self.assertEqual(fit.best_scale(LAPTOP, [800, 600]), 100)

    def test_a_window_that_never_fits_still_answers(self):
        self.assertEqual(fit.best_scale([800, 600], [2000, 2000]), 100)

    def test_a_medium_screen_takes_one_fifty(self):
        self.assertEqual(fit.best_scale([1920, 1080], [900, 640]), 150)


class LineTests(unittest.TestCase):
    def test_the_line_for_a_fit(self):
        self.assertIn("بتدخل", fit.fit(FULL_HD, [800, 600], 100)["line"])

    def test_the_line_for_a_scroll(self):
        self.assertIn("سكرول", fit.fit(FULL_HD, [800, 500], 200, slack=200)["line"])

    def test_the_line_for_too_big(self):
        self.assertIn("أكبر من الشاشة", fit.fit(FULL_HD, [800, 600], 200)["line"])

    def test_a_state_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            fit.describe("fine", 0, 0)


class SourceTests(unittest.TestCase):
    def test_the_module_draws_nothing(self):
        source = (LIB / "hidpi_fit.py").read_text(encoding="utf-8")
        for name in ("PyQt", "import os", "open(", "subprocess"):
            self.assertNotIn(name, source)

    def test_the_three_scales_are_the_ones_asked_for(self):
        self.assertEqual(fit.SCALES, (100, 150, 200))


if __name__ == "__main__":
    unittest.main()
