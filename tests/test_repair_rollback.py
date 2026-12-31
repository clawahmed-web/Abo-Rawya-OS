"""Going back after a repair failed: from a verified snapshot, and only then."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repair_attempts as attempts
import repair_rollback as rollback

DIGEST = "abcdef1234567890"


def snapshot(verified=True, digest=DIGEST):
    return {"digest": digest, "verified": verified}


def checkpoint():
    return {"entries": [{"path": "/etc/engine/engine.conf",
                         "before": {"sha256": DIGEST},
                         "after": {"sha256": DIGEST}}]}


def current_clean():
    return {"/etc/engine/engine.conf": DIGEST}


def request(**extra):
    body = {"trigger": rollback.TWO_FAILURES, "snapshot": snapshot(), "target": rollback.FILES,
            "checkpoint": checkpoint(), "current": current_clean()}
    body.update(extra)
    return body


class TriggerTests(unittest.TestCase):
    def test_no_trigger_means_no_rollback(self):
        self.assertFalse(rollback.rollback({"snapshot": snapshot()})["allowed"])

    def test_no_trigger_says_nothing_failed(self):
        self.assertIn("فشل", rollback.rollback({"snapshot": snapshot()})["reasons"][0])

    def test_an_unknown_trigger_is_refused(self):
        self.assertFalse(rollback.rollback(request(trigger="bored"))["allowed"])

    def test_two_failures_is_a_valid_trigger(self):
        self.assertTrue(rollback.rollback(request())["allowed"])

    def test_a_worse_check_is_a_valid_trigger(self):
        self.assertTrue(rollback.rollback(request(trigger=rollback.WORSE_CHECK))["allowed"])

    def test_the_owner_word_is_a_valid_trigger(self):
        self.assertTrue(rollback.rollback(request(trigger=rollback.OWNER_WORD))["allowed"])

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            rollback.rollback("rollback")


class SnapshotTests(unittest.TestCase):
    def test_a_missing_snapshot_is_refused(self):
        self.assertFalse(rollback.rollback(request(snapshot=None))["allowed"])

    def test_a_missing_snapshot_says_it_needs_one(self):
        self.assertIn("لقطة", rollback.rollback(request(snapshot=None))["reasons"][0])

    def test_an_unverified_snapshot_is_refused(self):
        self.assertFalse(rollback.rollback(request(snapshot=snapshot(verified=False)))["allowed"])

    def test_an_unverified_snapshot_says_so(self):
        self.assertIn("متحققة", rollback.rollback(request(snapshot=snapshot(verified=False)))["reasons"][0])

    def test_verified_is_not_enough_without_a_digest(self):
        answer = rollback.rollback(request(target=rollback.SYSTEM, free_gb=20,
                                           confirm="x", snapshot={"verified": True}))
        self.assertFalse(answer["allowed"])


class FilePlanTests(unittest.TestCase):
    def test_a_safe_file_plan_is_allowed(self):
        self.assertTrue(rollback.rollback(request())["allowed"])

    def test_an_allowed_rollback_carries_steps(self):
        self.assertTrue(rollback.rollback(request())["steps"])

    def test_a_file_changed_after_the_checkpoint_is_refused(self):
        answer = rollback.rollback(request(current={"/etc/engine/engine.conf": "f" * 16}))
        self.assertFalse(answer["allowed"])

    def test_the_conflict_is_named_in_the_reason(self):
        answer = rollback.rollback(request(current={"/etc/engine/engine.conf": "f" * 16}))
        self.assertTrue(any("خطة الملفات" in reason for reason in answer["reasons"]))

    def test_an_entry_without_a_digest_is_refused(self):
        answer = rollback.rollback(request(checkpoint={"entries": [{"path": "/etc/engine/engine.conf"}]}))
        self.assertFalse(answer["allowed"])

    def test_an_empty_checkpoint_is_refused(self):
        answer = rollback.rollback(request(checkpoint={"entries": []}, current={}))
        self.assertFalse(answer["allowed"])


class SystemTests(unittest.TestCase):
    def system(self, **extra):
        body = request(target=rollback.SYSTEM, free_gb=20, confirm=DIGEST[:8])
        body.update(extra)
        return body

    def test_a_full_system_rollback_without_media_is_refused(self):
        self.assertFalse(rollback.rollback(self.system())["allowed"])

    def test_the_gate_reason_is_carried(self):
        answer = rollback.rollback(self.system())
        self.assertIn("بوابة الاستعادة", answer["reasons"][0])

    def test_a_full_system_rollback_with_verified_media_is_allowed(self):
        answer = rollback.rollback(self.system(media={"kind": "usb", "verified": True}))
        self.assertTrue(answer["allowed"])

    def test_a_full_system_rollback_carries_steps(self):
        answer = rollback.rollback(self.system(media={"kind": "usb", "verified": True}))
        self.assertTrue(answer["steps"])

    def test_a_wrong_confirm_word_is_refused(self):
        answer = rollback.rollback(self.system(media={"kind": "usb", "verified": True}, confirm="zzz"))
        self.assertFalse(answer["allowed"])

    def test_an_unknown_target_is_refused(self):
        self.assertFalse(rollback.rollback(request(target="everything"))["allowed"])


class LineTests(unittest.TestCase):
    def test_an_allowed_line_says_allowed(self):
        self.assertIn("مسموح", rollback.describe(rollback.rollback(request())))

    def test_a_refused_line_carries_the_reason(self):
        answer = rollback.rollback({"trigger": rollback.TWO_FAILURES, "snapshot": None})
        self.assertIn("لقطة", rollback.describe(answer))

    def test_a_line_without_a_trigger_says_nothing_failed(self):
        self.assertIn("فشل", rollback.describe(rollback.rollback({"snapshot": snapshot()})))

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            rollback.describe(None)

    def test_is_allowed_is_false_for_junk(self):
        self.assertFalse(rollback.is_allowed(None))
        self.assertFalse(rollback.is_allowed({}))


class FromAttemptsTests(unittest.TestCase):
    def stopped_state(self):
        state = attempts.new_state()
        state = attempts.record(state, {"action": "restart_service", "verdict": attempts.FAILED})
        return attempts.record(state, {"action": "restart_service", "verdict": attempts.FAILED})

    def test_a_stopped_loop_asks_for_a_rollback(self):
        answer = rollback.for_attempts(self.stopped_state(), "restart_service", snapshot(), checkpoint(), current_clean())
        self.assertTrue(answer["allowed"])

    def test_a_running_loop_gets_no_rollback(self):
        answer = rollback.for_attempts(attempts.new_state(), "restart_service", snapshot(), checkpoint(), current_clean())
        self.assertFalse(answer["allowed"])

    def test_a_running_loop_says_nothing_failed(self):
        answer = rollback.for_attempts(attempts.new_state(), "restart_service", snapshot())
        self.assertIn("فشل", answer["reasons"][0])

    def test_a_stopped_loop_without_a_verified_snapshot_is_refused(self):
        answer = rollback.for_attempts(self.stopped_state(), "restart_service", snapshot(verified=False), checkpoint())
        self.assertFalse(answer["allowed"])


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "repair_rollback.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_triggers_are_named(self):
        self.assertEqual(rollback.TRIGGERS, ("two_failures", "worse_check", "owner_word"))

    def test_the_module_is_pure(self):
        first = rollback.rollback(request())
        second = rollback.rollback(request())
        self.assertEqual(first["allowed"], second["allowed"])

    def test_a_refused_rollback_has_no_steps(self):
        self.assertEqual(rollback.rollback({"snapshot": snapshot()})["steps"], [])


if __name__ == "__main__":
    unittest.main()
