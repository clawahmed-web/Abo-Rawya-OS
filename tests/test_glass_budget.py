"""The blur budget is a setting with a ceiling, and the fill is a number."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import glass_budget


class Budget(unittest.TestCase):
    def test_every_quality_preset_stays_under_the_owner_ceiling(self):
        for quality in glass_budget.QUALITIES:
            self.assertLessEqual(glass_budget.budget(quality)["layers"], glass_budget.CEILING)

    def test_quality_costs_more_than_performance(self):
        fast = glass_budget.budget("performance")
        best = glass_budget.budget("quality")
        self.assertLess(fast["layers"], best["layers"])
        self.assertLess(fast["blur"], best["blur"])

    def test_an_unknown_quality_is_refused(self):
        with self.assertRaises(ValueError):
            glass_budget.budget("ultra")

    def test_the_preset_is_a_copy_not_the_table(self):
        first = glass_budget.budget("balanced")
        first["layers"] = 0
        self.assertEqual(glass_budget.budget("balanced")["layers"], 2)

    def test_a_hand_built_budget_cannot_stack_more_than_the_ceiling(self):
        self.assertEqual(glass_budget.checked(3, 22), {"layers": 3, "blur": 22})
        with self.assertRaises(ValueError):
            glass_budget.checked(4, 22)

    def test_a_hand_built_budget_is_whole_numbers_within_range(self):
        for bad in ((1.5, 20), (2, "20"), (-1, 20), (2, 200)):
            with self.assertRaises(ValueError):
                glass_budget.checked(*bad)


class Plan(unittest.TestCase):
    def test_the_first_panels_get_the_real_blur_and_the_rest_fall_back(self):
        self.assertEqual(glass_budget.plan([True, True, True, True, True], layers=3),
                         [True, True, True, False, False])

    def test_a_panel_that_does_not_want_frost_does_not_spend_the_budget(self):
        self.assertEqual(glass_budget.plan([True, False, True], layers=2), [True, False, True])

    def test_no_panel_is_dropped_whatever_the_budget(self):
        asked = [True] * 7
        self.assertEqual(len(glass_budget.plan(asked, layers=1)), 7)

    def test_a_zero_budget_falls_back_for_everyone_instead_of_failing(self):
        self.assertEqual(glass_budget.plan([True, True], layers=0), [False, False])

    def test_a_budget_above_the_ceiling_is_refused(self):
        with self.assertRaises(ValueError):
            glass_budget.plan([True], layers=4)

    def test_flags_must_be_booleans(self):
        with self.assertRaises(ValueError):
            glass_budget.plan([1, 0])

    def test_panels_must_be_a_list(self):
        with self.assertRaises(ValueError):
            glass_budget.plan("panels")


class Fill(unittest.TestCase):
    def test_the_ratio_is_the_rows_share_of_the_content_area(self):
        self.assertAlmostEqual(glass_budget.fill_ratio(300, 600), 0.5)
        self.assertAlmostEqual(glass_budget.fill_ratio(0, 600), 0.0)
        self.assertAlmostEqual(glass_budget.fill_ratio(600, 600), 1.0)

    def test_a_content_area_of_zero_is_refused_not_divided(self):
        with self.assertRaises(ValueError):
            glass_budget.fill_ratio(10, 0)

    def test_rows_cannot_cover_more_than_the_content_area(self):
        with self.assertRaises(ValueError):
            glass_budget.fill_ratio(700, 600)

    def test_a_negative_area_is_refused(self):
        for bad in ((-1, 600), (10, -600)):
            with self.assertRaises(ValueError):
                glass_budget.fill_ratio(*bad)

    def test_the_report_line_is_a_whole_percentage(self):
        self.assertEqual(glass_budget.percent(0.874), 87)
        self.assertEqual(glass_budget.percent(0.5), 50)

    def test_a_ratio_outside_zero_to_one_is_refused(self):
        for bad in (-0.1, 1.2, "0.5"):
            with self.assertRaises(ValueError):
                glass_budget.percent(bad)


if __name__ == "__main__":
    unittest.main()
