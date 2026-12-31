"""A repair as ordered steps: a verified snapshot first, a check after."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repair_catalog as catalog
import repair_plan as plan


def request(action="restart_service", params=None, **extra):
    body = {"action": action, "params": params if params is not None else {"unit": "engine.service"}}
    body.update(extra)
    return body


class RefusedTests(unittest.TestCase):
    def test_a_forbidden_repair_gets_no_plan(self):
        answer = plan.plan(request("format_disk"))
        self.assertFalse(answer["allowed"])

    def test_a_refused_repair_has_no_steps(self):
        self.assertEqual(plan.plan(request("format_disk"))["steps"], [])

    def test_a_refused_repair_carries_the_reasons(self):
        self.assertTrue(plan.plan(request("format_disk"))["reasons"])

    def test_a_repair_without_a_verified_snapshot_gets_no_plan(self):
        answer = plan.plan(request(catalog.FIX_SETTING, {"path": "/etc/engine/engine.conf", "key": "port"},
                                   owner_word="fix_setting"))
        self.assertFalse(answer["allowed"])

    def test_a_repair_without_the_owner_word_gets_no_plan(self):
        answer = plan.plan(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}))
        self.assertFalse(answer["allowed"])

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            plan.plan("restart_service")

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            plan.describe("plan")


class StepTests(unittest.TestCase):
    def build(self, **extra):
        return plan.plan(request(**extra))

    def test_an_allowed_repair_has_steps(self):
        self.assertTrue(self.build()["steps"])

    def test_the_first_step_is_the_snapshot(self):
        self.assertEqual(self.build()["steps"][0]["kind"], plan.SNAPSHOT)

    def test_the_second_step_verifies_the_snapshot(self):
        self.assertEqual(self.build()["steps"][1]["kind"], plan.VERIFY)

    def test_the_verify_step_points_at_the_snapshot(self):
        self.assertEqual(self.build()["steps"][1]["verifies"], 1)

    def test_the_third_step_is_the_repair(self):
        self.assertEqual(self.build()["steps"][2]["kind"], plan.APPLY)

    def test_the_repair_step_names_the_action(self):
        self.assertEqual(self.build()["steps"][2]["action"], catalog.RESTART_SERVICE)

    def test_the_repair_step_carries_the_parameters(self):
        self.assertEqual(self.build()["steps"][2]["params"], {"unit": "engine.service"})

    def test_the_check_comes_after_the_repair(self):
        self.assertEqual(self.build()["steps"][3]["kind"], plan.CHECK)

    def test_the_comparison_comes_after_the_check(self):
        self.assertEqual(self.build()["steps"][4]["kind"], plan.COMPARE)

    def test_the_last_step_is_the_ledger(self):
        self.assertEqual(self.build()["steps"][-1]["kind"], plan.RECORD)

    def test_the_ledger_step_is_marked_immutable(self):
        self.assertTrue(self.build()["steps"][-1]["immutable"])

    def test_the_steps_are_numbered_in_order(self):
        self.assertEqual([step["order"] for step in self.build()["steps"]], [1, 2, 3, 4, 5, 6])

    def test_every_step_has_an_arabic_title(self):
        for step in self.build()["steps"]:
            self.assertTrue(step["title"])

    def test_the_plan_carries_the_risk(self):
        self.assertEqual(self.build()["risk"], catalog.LOW)

    def test_the_plan_says_whether_the_owner_must_speak(self):
        self.assertFalse(self.build()["needs_owner_word"])

    def test_a_cache_clear_plan_says_the_owner_must_speak(self):
        answer = plan.plan(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="clear_cache"))
        self.assertTrue(answer["needs_owner_word"])

    def test_a_setting_plan_needs_both_snapshot_and_word(self):
        answer = plan.plan(request(catalog.FIX_SETTING, {"path": "/etc/engine/engine.conf", "key": "port"},
                                   owner_word="fix_setting", snapshot_verified=True))
        self.assertTrue(answer["allowed"])
        self.assertTrue(answer["needs_owner_word"])


class RollbackTests(unittest.TestCase):
    def test_the_plan_says_rollback_is_from_the_snapshot(self):
        self.assertIn("اللقطة", plan.plan(request())["rollback"])

    def test_the_plan_does_not_offer_a_second_repair_as_rollback(self):
        self.assertIn("مش إصلاح تاني", plan.plan(request())["rollback"])


class AfterCheckTests(unittest.TestCase):
    def build(self):
        return plan.plan(request())

    def test_a_better_result_is_ok(self):
        self.assertTrue(plan.after_check(self.build(), {"verdict": "better"})["ok"])

    def test_a_same_result_is_ok(self):
        self.assertTrue(plan.after_check(self.build(), {"verdict": "same"})["ok"])

    def test_a_worse_result_needs_rollback(self):
        self.assertTrue(plan.after_check(self.build(), {"verdict": "worse"})["rollback"])

    def test_a_worse_result_is_not_ok(self):
        self.assertFalse(plan.after_check(self.build(), {"verdict": "worse"})["ok"])

    def test_an_unclear_result_does_not_roll_back_blindly(self):
        self.assertFalse(plan.after_check(self.build(), {"verdict": "unknown"})["rollback"])

    def test_an_unclear_result_stops(self):
        self.assertFalse(plan.after_check(self.build(), {"verdict": "unknown"})["ok"])

    def test_a_refused_plan_cannot_be_checked(self):
        self.assertFalse(plan.after_check(plan.plan(request("format_disk")), {"verdict": "better"})["ok"])

    def test_junk_is_refused(self):
        with self.assertRaises(ValueError):
            plan.after_check(self.build(), "better")


class CompleteTests(unittest.TestCase):
    def build(self):
        return plan.plan(request())

    def results(self, verdict="better"):
        return {1: {"ok": True}, 2: {"ok": True}, 3: {"ok": True},
                4: {"verdict": verdict}, 5: {"ok": True}, 6: {"ok": True}}

    def test_a_full_run_with_a_good_check_is_complete(self):
        self.assertTrue(plan.is_complete(self.build(), self.results()))

    def test_a_missing_step_is_not_complete(self):
        results = self.results()
        del results[5]
        self.assertFalse(plan.is_complete(self.build(), results))

    def test_a_worse_check_is_not_complete(self):
        self.assertFalse(plan.is_complete(self.build(), self.results("worse")))

    def test_a_refused_plan_is_never_complete(self):
        self.assertFalse(plan.is_complete(plan.plan(request("format_disk")), self.results()))

    def test_junk_results_are_not_complete(self):
        self.assertFalse(plan.is_complete(self.build(), "done"))


class DescribeTests(unittest.TestCase):
    def test_the_line_counts_the_steps(self):
        self.assertIn("6", plan.describe(plan.plan(request())))

    def test_the_line_says_the_first_step_is_a_snapshot(self):
        self.assertIn("لقطة", plan.describe(plan.plan(request())))

    def test_a_refused_line_says_the_guard_refused(self):
        self.assertIn("رفض", plan.describe(plan.plan(request("format_disk"))))

    def test_a_refused_line_carries_the_reason_itself(self):
        self.assertIn("الكتالوج", plan.describe(plan.plan(request("format_disk"))))


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "repair_plan.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_plan_is_pure(self):
        first = plan.plan(request())
        second = plan.plan(request())
        self.assertEqual(first, second)

    def test_every_plan_starts_with_a_snapshot(self):
        for action, params in ((catalog.RESTART_SERVICE, {"unit": "a.service"}),
                               (catalog.REPAIR_PACKAGE, {"package": "openssl"}),
                               (catalog.RESTORE_SNAPSHOT, {"snapshot_id": "s1"})):
            answer = plan.plan({"action": action, "params": params,
                                "owner_word": action, "snapshot_verified": True})
            self.assertEqual(answer["steps"][0]["kind"], plan.SNAPSHOT)


if __name__ == "__main__":
    unittest.main()
