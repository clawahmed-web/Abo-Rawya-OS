"""The dock must arrange cleanly, refuse politely, and show what is open."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from dock_model import (FOCUSED, IDLE, MAX_ITEMS, OK, REFUSED, RUNNING, describe, indicators,
                        move, normalise, pin, unpin)

INSTALLED = ("Files", "Browser", "Terminal", "Settings", "Photos")


class NormaliseTests(unittest.TestCase):
    def test_a_clean_list_is_kept_in_order(self):
        self.assertEqual(normalise(["Files", "Browser"]), ["Files", "Browser"])

    def test_duplicates_are_dropped(self):
        self.assertEqual(normalise(["Files", "Files", "Browser"]), ["Files", "Browser"])

    def test_unknown_applications_are_dropped_when_a_set_is_given(self):
        self.assertEqual(normalise(["Files", "Ghost"], INSTALLED), ["Files"])

    def test_the_list_is_capped(self):
        many = ["App{}".format(index) for index in range(MAX_ITEMS + 5)]
        self.assertEqual(len(normalise(many)), MAX_ITEMS)

    def test_a_non_list_is_refused(self):
        with self.assertRaises(ValueError):
            normalise("Files")


class PinTests(unittest.TestCase):
    def test_pinning_adds_to_the_end(self):
        result = pin(["Files"], "Browser", INSTALLED)
        self.assertEqual(result["state"], OK)
        self.assertEqual(result["items"], ["Files", "Browser"])

    def test_pinning_twice_is_refused_and_changes_nothing(self):
        result = pin(["Files"], "Files", INSTALLED)
        self.assertEqual(result["state"], REFUSED)
        self.assertEqual(result["items"], ["Files"])
        self.assertTrue(result["duplicate"])

    def test_pinning_an_uninstalled_application_is_refused(self):
        result = pin(["Files"], "Ghost", INSTALLED)
        self.assertEqual(result["state"], REFUSED)
        self.assertIn("not installed", result["reason"])

    def test_a_full_dock_refuses_a_new_application(self):
        full = ["App{}".format(index) for index in range(MAX_ITEMS)]
        result = pin(full, "Browser")
        self.assertEqual(result["state"], REFUSED)
        self.assertTrue(result["full"])
        self.assertEqual(len(result["items"]), MAX_ITEMS)

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            pin(["Files"], "   ")


class UnpinTests(unittest.TestCase):
    def test_unpinning_removes_only_that_application(self):
        result = unpin(["Files", "Browser", "Terminal"], "Browser")
        self.assertEqual(result["items"], ["Files", "Terminal"])

    def test_unpinning_something_absent_is_refused(self):
        result = unpin(["Files"], "Browser")
        self.assertEqual(result["state"], REFUSED)
        self.assertEqual(result["items"], ["Files"])


class MoveTests(unittest.TestCase):
    def test_moving_to_the_front(self):
        result = move(["Files", "Browser", "Terminal"], "Terminal", 0)
        self.assertEqual(result["items"], ["Terminal", "Files", "Browser"])

    def test_moving_past_the_end_lands_at_the_end(self):
        result = move(["Files", "Browser"], "Files", 99)
        self.assertEqual(result["items"], ["Browser", "Files"])
        self.assertEqual(result["position"], 1)

    def test_a_negative_position_lands_at_the_front(self):
        result = move(["Files", "Browser"], "Browser", -5)
        self.assertEqual(result["items"], ["Browser", "Files"])

    def test_moving_an_absent_application_is_refused(self):
        self.assertEqual(move(["Files"], "Ghost", 0)["state"], REFUSED)

    def test_a_fractional_position_is_refused(self):
        with self.assertRaises(ValueError):
            move(["Files"], "Files", 1.5)


class IndicatorTests(unittest.TestCase):
    def test_an_idle_application_shows_nothing(self):
        rows = indicators(["Files", "Browser"], running=["Browser"])
        self.assertEqual(rows[0], {"app": "Files", "indicator": IDLE})
        self.assertEqual(rows[1], {"app": "Browser", "indicator": RUNNING})

    def test_the_focused_application_is_marked(self):
        rows = indicators(["Files", "Browser"], running=["Files", "Browser"], focused="Browser")
        self.assertEqual(rows[1]["indicator"], FOCUSED)

    def test_focus_without_running_is_not_reported_as_focused(self):
        rows = indicators(["Files"], running=[], focused="Files")
        self.assertEqual(rows[0]["indicator"], IDLE)

    def test_unknown_running_names_are_ignored(self):
        rows = indicators(["Files"], running=["Ghost", ""])
        self.assertEqual(rows[0]["indicator"], IDLE)

    def test_a_non_collection_is_refused(self):
        with self.assertRaises(ValueError):
            indicators(["Files"], running="Files")


class DescribeTests(unittest.TestCase):
    def test_ok_sentence(self):
        self.assertTrue(describe(pin(["Files"], "Browser")) .startswith("Done"))

    def test_refused_sentence(self):
        self.assertTrue(describe(unpin(["Files"], "Browser")).startswith("Nothing changed"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "sure"})


if __name__ == "__main__":
    unittest.main()
