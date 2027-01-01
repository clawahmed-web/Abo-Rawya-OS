"""Taking the notification name, and giving it back."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import notification_owner as owner  # noqa: E402


class OwnerTests(unittest.TestCase):
    def test_an_empty_answer_means_nobody_owns_it(self):
        self.assertIsNone(owner.owner_of(""))
        self.assertIsNone(owner.owner_of("   "))

    def test_our_own_name_is_recognised(self):
        self.assertEqual(owner.owner_of(":1.42", ours=":1.42"), "ours")
        self.assertEqual(owner.owner_of(":1.42", ours=":1.7"), ":1.42")

    def test_an_owner_must_be_text(self):
        with self.assertRaises(ValueError):
            owner.owner_of(None)


class TakePlanTests(unittest.TestCase):
    def test_a_free_name_is_taken(self):
        self.assertEqual(owner.take_plan(None)["action"], owner.TAKE)

    def test_our_own_name_is_kept(self):
        self.assertEqual(owner.take_plan("ours")["action"], owner.KEEP)

    def test_another_owner_is_asked_about_by_default(self):
        plan = owner.take_plan(":1.42")
        self.assertEqual(plan["action"], owner.ASK)
        self.assertIn(":1.42", plan["reason"])

    def test_another_owner_is_replaced_only_when_allowed(self):
        plan = owner.take_plan(":1.42", replace_allowed=True)
        self.assertEqual(plan["action"], owner.TAKE)
        self.assertIn(":1.42", plan["reason"])

    def test_replace_allowed_must_be_yes_or_no(self):
        with self.assertRaises(ValueError):
            owner.take_plan(None, replace_allowed="yes")


class ExitPlanTests(unittest.TestCase):
    def test_a_name_we_never_took_is_left_alone(self):
        self.assertEqual(owner.exit_plan(False, ":1.42")["action"], owner.LEAVE)

    def test_a_free_name_needs_nothing(self):
        self.assertEqual(owner.exit_plan(True, None)["action"], owner.LEAVE)

    def test_someone_else_holding_it_after_we_took_it_is_reported(self):
        plan = owner.exit_plan(True, ":1.9")
        self.assertEqual(plan["action"], owner.ASK)
        self.assertIn(":1.9", plan["reason"])

    def test_took_must_be_yes_or_no(self):
        with self.assertRaises(ValueError):
            owner.exit_plan("yes", None)


class RestartPlanTests(unittest.TestCase):
    def test_no_crash_is_nothing(self):
        self.assertEqual(owner.restart_plan(False, "ours")["action"], owner.LEAVE)

    def test_a_name_left_ours_after_a_crash_is_reported(self):
        plan = owner.restart_plan(True, "ours")
        self.assertEqual(plan["action"], owner.ASK)
        self.assertIn("crash", plan["reason"])

    def test_a_name_that_went_back_by_itself_is_left(self):
        self.assertEqual(owner.restart_plan(True, ":1.42")["action"], owner.LEAVE)

    def test_crashed_must_be_yes_or_no(self):
        with self.assertRaises(ValueError):
            owner.restart_plan(1, "ours")


if __name__ == "__main__":
    unittest.main()
