"""One pass of the whole loop: detect, locate, explain, decide, check, record."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import maintenance_loop as loop
import repair_attempts as attempts


def detection(faults=(), gaps=(), line="فيه عطل."):
    return {"verdict": "fault" if faults else "quiet", "faults": list(faults),
            "noise": [], "gaps": list(gaps), "line": line}


def fault(component="engine.service"):
    return {"kind": "fault", "component": component, "reason": "الخدمة فاشلة."}


def location(located=True):
    return {"locations": [{"kind": "service", "component": "engine.service",
                           "where": "/etc/x", "located": located}], "placed": [],
            "unplaced": [], "unread": []}


def causes(confidence="high"):
    return {"causes": [{"component": "engine.service", "cause": "سبب", "confidence": confidence,
                        "label": "عالي", "next_step": "اقرا"}], "named": [], "unnamed": []}


def guard(allowed=True):
    return {"allowed": allowed, "reasons": [] if allowed else ["مرفوض: كلمة المالك مش بتسمّي الفعل."]}


def plan(allowed=True, action="restart_service"):
    return {"allowed": allowed, "action": action, "steps": [{"order": 1}] if allowed else [],
            "reasons": [] if allowed else ["الخطة مش هتتكتب."]}


def state(failures=0, stopped=False):
    log = attempts.new_state()
    for _ in range(failures):
        log = attempts.record(log, {"action": "restart_service", "verdict": attempts.FAILED})
    if stopped:
        log["stopped"] = True
        log["stopped_on"] = "restart_service"
    return log


class StageTests(unittest.TestCase):
    def test_the_order_is_fixed(self):
        self.assertEqual(loop.stage_order(), [loop.DETECT, loop.LOCATE, loop.EXPLAIN, loop.GUARD,
                                              loop.PLAN, loop.BUDGET, loop.CHECK, loop.LEDGER])

    def test_the_ceiling_is_two_attempts(self):
        self.assertEqual(loop.MAX_ATTEMPTS, 2)

    def test_a_quiet_pass_runs_only_the_detector(self):
        answer = loop.run(detection())
        self.assertEqual(answer["trace"][0]["state"], "quiet")
        self.assertEqual(answer["trace"][1]["state"], "skipped")

    def test_a_quiet_pass_has_no_verdict_of_repair(self):
        self.assertEqual(loop.run(detection())["verdict"], loop.QUIET)

    def test_a_gap_without_a_fault_is_unknown(self):
        self.assertEqual(loop.run(detection(gaps=["أ"]))["verdict"], loop.UNKNOWN)

    def test_no_detection_is_refused(self):
        with self.assertRaises(ValueError):
            loop.run(None)


class StoppingTests(unittest.TestCase):
    def test_an_unplaced_fault_stops_before_the_guard(self):
        answer = loop.run(detection([fault()]), location(located=False))
        self.assertEqual(answer["verdict"], loop.UNKNOWN)

    def test_an_unplaced_fault_names_the_location_stage(self):
        answer = loop.run(detection([fault()]), location(located=False))
        self.assertEqual(loop.stopped_at(answer), loop.LOCATE)

    def test_a_guard_refusal_stops_the_pass(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(allowed=False))
        self.assertEqual(answer["verdict"], loop.STOPPED)

    def test_the_guard_refusal_reason_is_carried(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(allowed=False))
        self.assertIn("كلمة المالك", answer["line"])

    def test_a_plan_refusal_stops_the_pass(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(allowed=False))
        self.assertEqual(answer["verdict"], loop.STOPPED)

    def test_a_stopped_counter_stops_the_pass(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(stopped=True))
        self.assertEqual(answer["verdict"], loop.STOPPED)

    def test_a_stopped_counter_names_the_budget_stage(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(stopped=True))
        self.assertEqual(loop.stopped_at(answer), loop.BUDGET)

    def test_two_failures_already_spent_stop_the_pass(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(failures=2))
        self.assertEqual(answer["verdict"], loop.STOPPED)

    def test_a_failed_check_stops_the_pass(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(),
                          after_check={"ok": False, "reason": "الفحص بعد الإصلاح طلع أوحش."})
        self.assertEqual(answer["verdict"], loop.STOPPED)

    def test_a_missing_check_is_not_a_pass(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state())
        self.assertEqual(answer["verdict"], loop.STOPPED)

    def test_a_missing_check_says_so(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state())
        self.assertIn("الفحص", answer["line"])


class RepairTests(unittest.TestCase):
    def run_ok(self, **extra):
        return loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(),
                        after_check={"ok": True}, **extra)

    def test_a_good_check_repairs(self):
        self.assertEqual(self.run_ok()["verdict"], loop.REPAIRED)

    def test_a_repair_is_recognised(self):
        self.assertTrue(loop.is_repaired(self.run_ok()))

    def test_a_repair_does_not_need_the_owner(self):
        self.assertFalse(self.run_ok()["needs_owner"])

    def test_a_repair_counts_one_attempt(self):
        self.assertEqual(self.run_ok()["attempts_used"], 1)

    def test_a_repair_after_one_failure_counts_two(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(failures=1),
                          after_check={"ok": True})
        self.assertEqual(answer["attempts_used"], 2)

    def test_every_stage_runs_on_a_good_pass(self):
        states = [item["state"] for item in self.run_ok()["trace"]]
        self.assertNotIn("skipped", states)

    def test_the_ledger_line_says_success(self):
        self.assertIn("اتنفّذ", self.run_ok()["ledger_line"])

    def test_a_stopped_pass_still_has_a_ledger_line(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(allowed=False))
        self.assertTrue(answer["ledger_line"])


class ReportTests(unittest.TestCase):
    def test_a_located_fault_needing_the_owner_is_reported(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(allowed=False))
        self.assertTrue(answer["needs_owner"])

    def test_the_trace_records_the_location_count(self):
        answer = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(),
                          after_check={"ok": True})
        locate_stage = [item for item in answer["trace"] if item["stage"] == loop.LOCATE][0]
        self.assertIn("1", locate_stage["note"])

    def test_the_trace_records_an_unknown_cause(self):
        answer = loop.run(detection([fault()]), location(), causes(confidence="unknown"), guard(allowed=False))
        explain_stage = [item for item in answer["trace"] if item["stage"] == loop.EXPLAIN][0]
        self.assertEqual(explain_stage["state"], "unknown")

    def test_describe_returns_the_line(self):
        self.assertTrue(loop.describe(loop.run(detection())))

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            loop.describe(None)

    def test_is_repaired_is_false_for_junk(self):
        self.assertFalse(loop.is_repaired(None))

    def test_stopped_at_refuses_junk(self):
        with self.assertRaises(ValueError):
            loop.stopped_at(None)

    def test_a_quiet_pass_has_no_stop_stage(self):
        self.assertIsNone(loop.stopped_at(loop.run(detection())))


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "maintenance_loop.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(),
                         after_check={"ok": True})
        second = loop.run(detection([fault()]), location(), causes(), guard(), plan(), state(),
                          after_check={"ok": True})
        self.assertEqual(first["line"], second["line"])

    def test_the_verdicts_are_named(self):
        self.assertEqual(loop.VERDICTS, ("quiet", "repaired", "stopped", "unknown"))


if __name__ == "__main__":
    unittest.main()
