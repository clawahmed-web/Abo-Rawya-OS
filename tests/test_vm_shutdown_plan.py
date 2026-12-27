"""A guest must close in order: ask it, wait, and never force without the owner.

The plan is a pure function, so every case here is checked without a machine and
without libvirt.
"""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from vm_shutdown_plan import (ASK_ACTION, FORCE_ACTION, GRACE_SECONDS, NOTHING_ACTION,
                              REFUSE_ACTION, REQUEST_ACTION, WAIT_ACTION, describe_plan,
                              plan_shutdown)


class FirstRequestTests(unittest.TestCase):
    def test_running_guest_is_asked_first(self):
        plan = plan_shutdown("running")
        self.assertEqual(plan["action"], REQUEST_ACTION)
        self.assertIn("grace period", plan["reason"])

    def test_paused_guest_is_asked_not_forced(self):
        self.assertEqual(plan_shutdown("paused")["action"], REQUEST_ACTION)

    def test_already_off_guest_needs_nothing(self):
        self.assertEqual(plan_shutdown("shut off")["action"], NOTHING_ACTION)

    def test_crashed_guest_is_not_started_or_forced_by_this_plan(self):
        self.assertEqual(plan_shutdown("crashed")["action"], NOTHING_ACTION)

    def test_unknown_state_is_refused(self):
        plan = plan_shutdown("teleporting")
        self.assertEqual(plan["action"], REFUSE_ACTION)
        self.assertIn("teleporting", plan["reason"])


class GracePeriodTests(unittest.TestCase):
    def test_inside_the_grace_period_it_waits(self):
        plan = plan_shutdown("running", requested_seconds=30)
        self.assertEqual(plan["action"], WAIT_ACTION)
        self.assertEqual(plan["remaining_seconds"], GRACE_SECONDS - 30)

    def test_exactly_at_the_limit_is_no_longer_waiting(self):
        self.assertEqual(plan_shutdown("running", requested_seconds=GRACE_SECONDS)["action"],
                         ASK_ACTION)

    def test_one_second_short_still_waits(self):
        self.assertEqual(
            plan_shutdown("running", requested_seconds=GRACE_SECONDS - 1)["action"], WAIT_ACTION)

    def test_custom_grace_period_is_honoured(self):
        self.assertEqual(plan_shutdown("running", requested_seconds=20,
                                       grace_seconds=60)["action"], WAIT_ACTION)
        self.assertEqual(plan_shutdown("running", requested_seconds=60,
                                       grace_seconds=60)["action"], ASK_ACTION)


class ConsentTests(unittest.TestCase):
    def test_expired_without_consent_asks_the_owner(self):
        plan = plan_shutdown("running", requested_seconds=GRACE_SECONDS + 5)
        self.assertEqual(plan["action"], ASK_ACTION)
        self.assertIn("ask the owner", plan["reason"])

    def test_expired_with_consent_forces_off(self):
        plan = plan_shutdown("running", requested_seconds=GRACE_SECONDS + 5,
                             consent_to_force=True)
        self.assertEqual(plan["action"], FORCE_ACTION)

    def test_consent_does_not_skip_the_grace_period(self):
        plan = plan_shutdown("running", requested_seconds=10, consent_to_force=True)
        self.assertEqual(plan["action"], WAIT_ACTION)

    def test_consent_on_an_off_guest_changes_nothing(self):
        self.assertEqual(plan_shutdown("shut off", consent_to_force=True)["action"],
                         NOTHING_ACTION)

    def test_consent_on_an_unknown_state_is_still_refused(self):
        self.assertEqual(plan_shutdown("weird", consent_to_force=True)["action"], REFUSE_ACTION)


class InputTests(unittest.TestCase):
    def test_state_must_be_text(self):
        with self.assertRaises(ValueError):
            plan_shutdown(None)
        with self.assertRaises(ValueError):
            plan_shutdown("   ")

    def test_negative_elapsed_time_is_refused(self):
        with self.assertRaises(ValueError):
            plan_shutdown("running", requested_seconds=-1)

    def test_negative_grace_is_refused(self):
        with self.assertRaises(ValueError):
            plan_shutdown("running", grace_seconds=-5)

    def test_boolean_is_not_a_number_of_seconds(self):
        with self.assertRaises(ValueError):
            plan_shutdown("running", requested_seconds=True)

    def test_state_is_matched_case_insensitively(self):
        self.assertEqual(plan_shutdown("  RUNNING ")["action"], REQUEST_ACTION)


class DescribeTests(unittest.TestCase):
    def test_every_action_has_a_sentence(self):
        for state, kwargs in (("shut off", {}), ("running", {}),
                              ("running", {"requested_seconds": 5}),
                              ("running", {"requested_seconds": 999}),
                              ("running", {"requested_seconds": 999, "consent_to_force": True}),
                              ("weird", {})):
            plan = plan_shutdown(state, **kwargs)
            sentence = describe_plan(plan)
            self.assertTrue(sentence.endswith("."), sentence)

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe_plan({"action": "delete-everything"})
        with self.assertRaises(ValueError):
            describe_plan("wait")


if __name__ == "__main__":
    unittest.main()
