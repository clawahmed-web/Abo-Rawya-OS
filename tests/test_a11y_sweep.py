"""The eight-hour accessibility sweep is planned, and its budget is honest."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import a11y_sweep as sweep  # noqa: E402


class BudgetTests(unittest.TestCase):
    def test_the_phases_add_up_to_eight_hours(self):
        self.assertEqual(sweep.total_minutes(), 8 * 60)

    def test_the_default_plan_fits_its_budget(self):
        self.assertTrue(sweep.plan()["fits"])

    def test_a_smaller_budget_is_short_and_says_by_how_much(self):
        answer = sweep.plan(budget=400)
        self.assertFalse(answer["fits"])
        self.assertEqual(answer["shortfall"], 80)

    def test_a_bigger_budget_still_fits(self):
        self.assertTrue(sweep.plan(budget=600)["fits"])

    def test_a_budget_must_be_positive(self):
        with self.assertRaises(ValueError):
            sweep.plan(budget=0)

    def test_a_budget_is_not_a_boolean(self):
        with self.assertRaises(ValueError):
            sweep.plan(budget=True)

    def test_a_short_budget_is_refused_with_the_number(self):
        with self.assertRaises(ValueError) as caught:
            sweep.require_plan(budget=100)
        self.assertIn("380", str(caught.exception))


class PlanTests(unittest.TestCase):
    def test_every_phase_says_what_it_checks(self):
        for phase in sweep.plan()["phases"]:
            self.assertTrue(phase["checks"].strip())

    def test_the_phases_run_in_order(self):
        phases = sweep.plan()["phases"]
        for before, after in zip(phases, phases[1:]):
            self.assertEqual(before["end"], after["start"])

    def test_the_first_phase_starts_at_the_start_time(self):
        self.assertEqual(sweep.plan("22:00")["phases"][0]["start"], "22:00")

    def test_the_last_phase_ends_eight_hours_later(self):
        self.assertEqual(sweep.plan("22:00")["phases"][-1]["end"], "06:00")

    def test_a_plan_that_crosses_midnight_wraps(self):
        self.assertEqual(sweep.plan("20:00")["phases"][-1]["end"], "04:00")

    def test_the_total_is_the_sum_of_the_phases(self):
        answer = sweep.plan()
        self.assertEqual(answer["total"], sum(phase["minutes"] for phase in answer["phases"]))

    def test_a_bad_start_time_is_refused(self):
        with self.assertRaises(ValueError):
            sweep.plan("22:0")

    def test_an_impossible_clock_time_is_refused(self):
        with self.assertRaises(ValueError):
            sweep.plan("24:00")

    def test_the_phase_names_are_unique(self):
        names = [phase["name"] for phase in sweep.plan()["phases"]]
        self.assertEqual(len(names), len(set(names)))


class CoverageTests(unittest.TestCase):
    def test_nothing_done_is_zero(self):
        self.assertEqual(sweep.coverage([])["percent"], 0.0)

    def test_everything_done_is_a_hundred(self):
        names = [phase["name"] for phase in sweep.plan()["phases"]]
        self.assertEqual(sweep.coverage(names)["percent"], 100.0)

    def test_the_finished_phases_are_named(self):
        self.assertEqual(sweep.coverage(["keyboard"])["done"], ["keyboard"])

    def test_what_is_left_is_named(self):
        answer = sweep.coverage(["keyboard"])
        self.assertIn("forms", answer["remaining"])
        self.assertNotIn("keyboard", answer["remaining"])

    def test_the_minutes_are_counted_from_the_phases(self):
        self.assertEqual(sweep.coverage(["keyboard"])["minutes"], 90)

    def test_an_unknown_phase_is_refused(self):
        with self.assertRaises(ValueError):
            sweep.coverage(["everything"])

    def test_a_coverage_list_is_required(self):
        with self.assertRaises(ValueError):
            sweep.coverage("keyboard")


if __name__ == "__main__":
    unittest.main()
