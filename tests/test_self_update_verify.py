"""After a self-update: did it work, and if not, go back."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import self_update_verify as verify


def check(name, ok=True):
    return {"name": name, "ok": ok}


def request(**extra):
    body = {"from": "1.3", "to": "1.4",
            "checks": [check("services"), check("packages"), check("boot")],
            "expected": ["services", "packages", "boot"],
            "snapshot": {"digest": "b" * 64, "verified": True}}
    body.update(extra)
    return body


class KeepTests(unittest.TestCase):
    def test_all_checks_passing_keeps_the_update(self):
        self.assertEqual(verify.verify(request())["verdict"], verify.KEEP)

    def test_a_kept_update_is_kept(self):
        self.assertTrue(verify.is_kept(verify.verify(request())))

    def test_a_kept_update_needs_no_rollback(self):
        self.assertFalse(verify.needs_rollback(verify.verify(request())))

    def test_the_kept_line_names_the_version(self):
        self.assertIn("1.4", verify.verify(request())["line"])

    def test_the_kept_line_counts_the_checks(self):
        self.assertIn("3", verify.verify(request())["line"])

    def test_no_expected_list_still_keeps_a_clean_run(self):
        self.assertEqual(verify.verify(request(expected=[]))["verdict"], verify.KEEP)


class RollbackTests(unittest.TestCase):
    def test_one_failed_check_goes_back(self):
        answer = verify.verify(request(checks=[check("services"), check("packages", ok=False)]))
        self.assertEqual(answer["verdict"], verify.ROLLBACK)

    def test_the_failing_check_is_named(self):
        answer = verify.verify(request(checks=[check("services"), check("packages", ok=False)]))
        self.assertEqual(answer["failed"], ["packages"])

    def test_two_failures_are_both_named(self):
        answer = verify.verify(request(checks=[check("a", ok=False), check("b", ok=False)]))
        self.assertEqual(answer["failed"], ["a", "b"])

    def test_a_rollback_is_asked_for(self):
        answer = verify.verify(request(checks=[check("a", ok=False)]))
        self.assertTrue(verify.needs_rollback(answer))

    def test_a_rollback_is_not_kept(self):
        answer = verify.verify(request(checks=[check("a", ok=False)]))
        self.assertFalse(verify.is_kept(answer))

    def test_the_rollback_line_says_go_back_from_the_snapshot(self):
        answer = verify.verify(request(checks=[check("a", ok=False)]))
        self.assertIn("اللقطة", answer["line"])

    def test_a_failure_beats_a_missing_check(self):
        answer = verify.verify(request(checks=[check("a", ok=False)],
                                       expected=["a", "b"]))
        self.assertEqual(answer["verdict"], verify.ROLLBACK)


class UnknownTests(unittest.TestCase):
    def test_no_checks_is_unknown(self):
        self.assertEqual(verify.verify(request(checks=[]))["verdict"], verify.UNKNOWN)

    def test_no_checks_is_not_a_pass(self):
        self.assertFalse(verify.is_kept(verify.verify(request(checks=[]))))

    def test_no_checks_says_nothing_was_proven(self):
        self.assertIn("مفيش دليل", verify.verify(request(checks=[]))["line"])

    def test_a_missing_expected_check_is_unknown(self):
        answer = verify.verify(request(checks=[check("services")]))
        self.assertEqual(answer["verdict"], verify.UNKNOWN)

    def test_a_missing_check_is_named(self):
        answer = verify.verify(request(checks=[check("services")]))
        self.assertEqual(answer["missing"], ["packages", "boot"])

    def test_a_missing_check_does_not_go_back(self):
        answer = verify.verify(request(checks=[check("services")]))
        self.assertFalse(verify.needs_rollback(answer))

    def test_a_check_that_is_not_true_is_not_a_pass(self):
        answer = verify.verify(request(checks=[check("services", ok="yes")]))
        self.assertEqual(answer["verdict"], verify.ROLLBACK)


class RollbackRequestTests(unittest.TestCase):
    def test_the_request_carries_the_worse_check_trigger(self):
        self.assertEqual(verify.rollback_request(request())["trigger"], "worse_check")

    def test_the_request_carries_the_snapshot(self):
        self.assertEqual(verify.rollback_request(request())["snapshot"]["digest"], "b" * 64)

    def test_an_unverified_snapshot_is_refused(self):
        with self.assertRaises(ValueError):
            verify.rollback_request(request(snapshot={"digest": "b" * 64, "verified": False}))

    def test_a_missing_snapshot_is_refused(self):
        with self.assertRaises(ValueError):
            verify.rollback_request(request(snapshot=None))

    def test_the_target_can_be_the_whole_system(self):
        self.assertEqual(verify.rollback_request(request(), target="system")["target"], "system")

    def test_the_checkpoint_and_current_travel_along(self):
        body = request(checkpoint={"entries": []}, current={"/x": "d"})
        answer = verify.rollback_request(body)
        self.assertEqual(answer["checkpoint"], {"entries": []})

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            verify.rollback_request("1.4")


class AnswerTests(unittest.TestCase):
    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            verify.describe(None)

    def test_describe_refuses_an_unknown_verdict(self):
        with self.assertRaises(ValueError):
            verify.describe({"verdict": "maybe"})

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            verify.verify("1.4")

    def test_a_check_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            verify.verify(request(checks=[{"ok": True}]))

    def test_checks_that_are_not_a_list_are_refused(self):
        with self.assertRaises(ValueError):
            verify.verify(request(checks="services"))

    def test_is_kept_is_false_for_junk(self):
        self.assertFalse(verify.is_kept(None))

    def test_needs_rollback_is_false_for_junk(self):
        self.assertFalse(verify.needs_rollback({}))


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "self_update_verify.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = verify.verify(request())
        second = verify.verify(request())
        self.assertEqual(first, second)

    def test_the_request_is_not_changed(self):
        given = request()
        before = repr(given)
        verify.verify(given)
        self.assertEqual(repr(given), before)

    def test_the_verdicts_are_named(self):
        self.assertEqual(verify.VERDICTS, ("keep", "rollback", "unknown"))


if __name__ == "__main__":
    unittest.main()
