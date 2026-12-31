"""Two failures on the same repair is a stop, a rollback and a report."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repair_attempts as attempts


def attempt(action="restart_service", verdict=attempts.FAILED, when="t"):
    return {"action": action, "verdict": verdict, "when": when}


def after(*entries):
    state = attempts.new_state()
    for entry in entries:
        state = attempts.record(state, entry)
    return state


class StartTests(unittest.TestCase):
    def test_a_new_state_has_no_attempts(self):
        self.assertEqual(attempts.new_state()["attempts"], [])

    def test_a_new_state_is_not_stopped(self):
        self.assertFalse(attempts.new_state()["stopped"])

    def test_nothing_is_stopped_at_the_start(self):
        self.assertFalse(attempts.is_stopped(attempts.new_state()))

    def test_the_first_attempt_is_allowed(self):
        self.assertTrue(attempts.decision(attempts.new_state(), "restart_service")["allowed"])

    def test_the_first_attempt_needs_no_rollback(self):
        self.assertFalse(attempts.decision(attempts.new_state(), "restart_service")["needs_rollback"])

    def test_no_failures_yet(self):
        self.assertEqual(attempts.failures_for(attempts.new_state(), "restart_service"), 0)


class RecordTests(unittest.TestCase):
    def test_one_attempt_is_recorded(self):
        self.assertEqual(len(after(attempt())["attempts"]), 1)

    def test_the_input_state_is_not_changed(self):
        state = attempts.new_state()
        attempts.record(state, attempt())
        self.assertEqual(state["attempts"], [])

    def test_a_missing_action_is_refused(self):
        with self.assertRaises(ValueError):
            attempts.record(attempts.new_state(), {"verdict": "failed"})

    def test_an_unknown_verdict_is_refused(self):
        with self.assertRaises(ValueError):
            attempts.record(attempts.new_state(), attempt(verdict="maybe"))

    def test_a_non_dict_attempt_is_refused(self):
        with self.assertRaises(ValueError):
            attempts.record(attempts.new_state(), "failed")

    def test_a_non_dict_state_is_refused(self):
        with self.assertRaises(ValueError):
            attempts.record("state", attempt())

    def test_the_when_is_kept(self):
        self.assertEqual(after(attempt(when="10:00"))["attempts"][0]["when"], "10:00")


class LimitTests(unittest.TestCase):
    def test_one_failure_still_allows_a_second_try(self):
        self.assertTrue(attempts.decision(after(attempt()), "restart_service")["allowed"])

    def test_one_failure_says_one_more_is_allowed(self):
        self.assertIn("محاولة تانية", attempts.decision(after(attempt()), "restart_service")["reason"])

    def test_two_failures_stop_the_loop(self):
        self.assertFalse(attempts.decision(after(attempt(), attempt()), "restart_service")["allowed"])

    def test_two_failures_ask_for_a_rollback(self):
        self.assertTrue(attempts.decision(after(attempt(), attempt()), "restart_service")["needs_rollback"])

    def test_two_failures_mark_the_state_stopped(self):
        self.assertTrue(attempts.is_stopped(after(attempt(), attempt())))

    def test_the_stopped_state_names_the_action(self):
        self.assertEqual(after(attempt(), attempt())["stopped_on"], "restart_service")

    def test_the_stop_line_says_no_third_try(self):
        self.assertIn("مفيش محاولة تالتة", attempts.decision(after(attempt(), attempt()), "restart_service")["reason"])

    def test_the_stop_line_says_rollback(self):
        self.assertIn("اللقطة", attempts.decision(after(attempt(), attempt()), "restart_service")["reason"])

    def test_the_stop_line_says_the_owner_is_told(self):
        self.assertIn("بلاغ", attempts.decision(after(attempt(), attempt()), "restart_service")["reason"])

    def test_the_limit_is_two(self):
        self.assertEqual(attempts.LIMIT, 2)

    def test_the_count_is_reported(self):
        self.assertEqual(attempts.decision(after(attempt(), attempt()), "restart_service")["count"], 2)


class OtherActionTests(unittest.TestCase):
    def test_failures_on_one_action_do_not_stop_another(self):
        state = after(attempt(), attempt())
        self.assertFalse(attempts.decision(state, "repair_package")["allowed"])

    def test_a_different_action_is_not_counted(self):
        self.assertEqual(attempts.failures_for(after(attempt()), "repair_package"), 0)

    def test_the_stop_blocks_every_action(self):
        state = after(attempt(), attempt())
        self.assertTrue(attempts.is_stopped(state))
        self.assertFalse(attempts.decision(state, "clear_cache")["allowed"])

    def test_the_stopped_reason_names_the_original_action(self):
        state = after(attempt(), attempt())
        self.assertIn("restart_service", attempts.decision(state, "clear_cache")["reason"])


class SuccessTests(unittest.TestCase):
    def test_a_success_clears_the_count(self):
        self.assertEqual(attempts.failures_for(after(attempt(), attempt(verdict=attempts.DONE)), "restart_service"), 0)

    def test_a_success_after_one_failure_allows_another_try(self):
        state = after(attempt(), attempt(verdict=attempts.DONE), attempt())
        self.assertTrue(attempts.decision(state, "restart_service")["allowed"])

    def test_a_success_does_not_unstop_a_stopped_loop(self):
        state = after(attempt(), attempt(), attempt(verdict=attempts.DONE))
        self.assertTrue(attempts.is_stopped(state))

    def test_a_success_line_says_the_count_was_cleared(self):
        self.assertIn("اتصفّر", attempts.report_line(after(attempt(verdict=attempts.DONE)), "restart_service"))


class UnknownTests(unittest.TestCase):
    def test_an_unfinished_attempt_is_not_a_failure(self):
        self.assertEqual(attempts.failures_for(after(attempt(verdict=attempts.UNKNOWN)), "restart_service"), 0)

    def test_an_unfinished_attempt_is_not_a_success(self):
        self.assertEqual(attempts.failures_for(after(attempt(), attempt(verdict=attempts.UNKNOWN)), "restart_service"), 1)

    def test_two_unfinished_attempts_do_not_stop(self):
        state = after(attempt(verdict=attempts.UNKNOWN), attempt(verdict=attempts.UNKNOWN))
        self.assertFalse(attempts.is_stopped(state))

    def test_an_unfinished_attempt_does_not_clear_a_failure(self):
        state = after(attempt(), attempt(verdict=attempts.UNKNOWN), attempt())
        self.assertTrue(attempts.is_stopped(state))


class ReportTests(unittest.TestCase):
    def test_an_empty_state_says_ready(self):
        self.assertIn("مسموح", attempts.report_line(attempts.new_state(), "restart_service"))

    def test_a_stopped_state_says_stopped(self):
        self.assertIn("وقفنا", attempts.report_line(after(attempt(), attempt())))

    def test_report_line_refuses_junk(self):
        with self.assertRaises(ValueError):
            attempts.report_line("state")

    def test_is_stopped_refuses_junk(self):
        with self.assertRaises(ValueError):
            attempts.is_stopped(None)

    def test_failures_for_refuses_junk(self):
        with self.assertRaises(ValueError):
            attempts.failures_for(None, "restart_service")


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "repair_attempts.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = after(attempt(), attempt())
        second = after(attempt(), attempt())
        self.assertEqual(first, second)

    def test_the_verdicts_are_named(self):
        self.assertEqual((attempts.FAILED, attempts.DONE, attempts.UNKNOWN), ("failed", "done", "unknown"))


if __name__ == "__main__":
    unittest.main()
