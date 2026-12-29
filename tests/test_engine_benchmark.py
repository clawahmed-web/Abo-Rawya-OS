"""The harness scores what it is given, and says plainly what it could not run."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import engine_benchmark as bench


def task(task_id="q001", prompt="اكتب جملة", checks=None):
    return {"id": task_id, "prompt": prompt,
            "checks": checks if checks is not None else [{"kind": "is_arabic", "value": True}]}


def hundred():
    return [task("q{:03d}".format(n)) for n in range(1, 101)]


class ValidationTests(unittest.TestCase):
    def test_a_task_needs_checks(self):
        with self.assertRaises(ValueError):
            bench.validate_task({"id": "a", "prompt": "ب", "checks": []})

    def test_a_task_needs_a_prompt(self):
        with self.assertRaises(ValueError):
            bench.validate_task({"id": "a", "prompt": "  ", "checks": [{"kind": "is_arabic", "value": True}]})

    def test_an_unknown_check_kind_is_refused(self):
        with self.assertRaises(ValueError):
            bench.validate_task(task(checks=[{"kind": "rhymes", "value": "x"}]))

    def test_a_length_check_needs_a_number(self):
        with self.assertRaises(ValueError):
            bench.validate_task(task(checks=[{"kind": "max_chars", "value": "طويل"}]))

    def test_a_phrase_check_needs_a_phrase(self):
        with self.assertRaises(ValueError):
            bench.validate_task(task(checks=[{"kind": "contains", "value": "  "}]))

    def test_the_hundred_is_enforced(self):
        with self.assertRaises(ValueError):
            bench.validate_tasks(hundred()[:99])

    def test_a_hundred_valid_tasks_pass(self):
        self.assertEqual(len(bench.validate_tasks(hundred())), 100)

    def test_a_repeated_id_is_refused(self):
        tasks = hundred()
        tasks[1]["id"] = tasks[0]["id"]
        with self.assertRaises(ValueError):
            bench.validate_tasks(tasks)


class CheckTests(unittest.TestCase):
    def test_a_phrase_that_is_there_passes(self):
        self.assertTrue(bench.check_one({"kind": "contains", "value": "قهوة"}, "بحب القهوة")["passed"])

    def test_a_phrase_that_is_missing_fails_with_a_reason(self):
        result = bench.check_one({"kind": "contains", "value": "قهوة"}, "بحب الشاي")
        self.assertFalse(result["passed"])
        self.assertIn("قهوة", result["reason"])

    def test_a_forbidden_phrase_passes_when_absent(self):
        self.assertTrue(bench.check_one({"kind": "not_contains", "value": "مش"}, "أنا رايح")["passed"])

    def test_a_forbidden_phrase_fails_when_present(self):
        self.assertFalse(bench.check_one({"kind": "not_contains", "value": "مش"}, "مش عارف")["passed"])

    def test_a_short_answer_passes_the_length_check(self):
        self.assertTrue(bench.check_one({"kind": "max_chars", "value": 10}, "قصير")["passed"])

    def test_a_long_answer_fails_the_length_check(self):
        self.assertFalse(bench.check_one({"kind": "max_chars", "value": 3}, "طويل خالص")["passed"])

    def test_arabic_is_recognised(self):
        self.assertTrue(bench.is_arabic("أهلاً"))

    def test_latin_is_not_arabic(self):
        self.assertFalse(bench.is_arabic("hello"))

    def test_the_arabic_check_can_ask_for_the_opposite(self):
        self.assertTrue(bench.check_one({"kind": "is_arabic", "value": False}, "hello")["passed"])

    def test_a_task_passes_only_when_every_check_passes(self):
        scored = bench.score(task(checks=[{"kind": "contains", "value": "قهوة"},
                                          {"kind": "max_chars", "value": 50}]),
                             "بحب القهوة")
        self.assertTrue(scored["passed"])

    def test_one_failing_check_fails_the_task(self):
        scored = bench.score(task(checks=[{"kind": "contains", "value": "قهوة"},
                                          {"kind": "not_contains", "value": "قهوة"}]),
                             "بحب القهوة")
        self.assertFalse(scored["passed"])


class RunTests(unittest.TestCase):
    def test_a_good_engine_passes_every_task(self):
        results = bench.run([task("q1"), task("q2")],
                            lambda messages: {"ok": True, "text": "تمام", "spent": 5})
        self.assertEqual([item["status"] for item in results], ["passed", "passed"])

    def test_the_engine_is_asked_the_task_prompt(self):
        asked = []

        def ask(messages):
            asked.append(messages[0]["content"])
            return {"ok": True, "text": "تمام", "spent": 1}

        bench.run([task("q1", prompt="قوللي حاجة")], ask)
        self.assertEqual(asked, ["قوللي حاجة"])

    def test_a_wrong_answer_is_a_failure(self):
        results = bench.run([task("q1")], lambda messages: {"ok": True, "text": "hello", "spent": 1})
        self.assertEqual(results[0]["status"], "failed")

    def test_a_stopped_engine_leaves_the_rest_not_run(self):
        results = bench.run([task("q1"), task("q2")],
                            lambda messages: {"ok": False, "reason": "daily_free_limit"})
        self.assertEqual([item["status"] for item in results], [bench.STOPPED, bench.STOPPED])

    def test_the_stop_reason_is_kept(self):
        results = bench.run([task("q1")], lambda messages: {"ok": False, "reason": "no_credentials"})
        self.assertEqual(results[0]["reason"], "no_credentials")

    def test_a_stop_is_not_counted_as_a_failure(self):
        results = bench.run([task("q1")], lambda messages: {"ok": False, "reason": "no_credentials"})
        self.assertIsNone(results[0]["passed"])

    def test_too_many_failures_stops_the_run(self):
        results = bench.run(hundred(), lambda messages: {"ok": True, "text": "hello", "spent": 1},
                            stop_after_failures=3)
        self.assertEqual(results[-1]["status"], bench.STOPPED)
        self.assertEqual(results[-1]["reason"], "too_many_failures")

    def test_an_engine_that_is_not_a_function_is_refused(self):
        with self.assertRaises(ValueError):
            bench.run([task()], "ask")


class SummaryTests(unittest.TestCase):
    def test_the_sum_keeps_passed_and_failed_apart(self):
        results = [{"status": "passed", "spent": 10}, {"status": "failed", "spent": 4}]
        self.assertEqual(bench.summary(results)["passed"], 1)
        self.assertEqual(bench.summary(results)["failed"], 1)

    def test_what_was_not_run_is_counted_separately(self):
        results = [{"status": "passed", "spent": 1}, {"status": bench.STOPPED, "spent": 0}]
        self.assertEqual(bench.summary(results)["not_run"], 1)

    def test_the_cost_of_the_run_is_added_up(self):
        results = [{"status": "passed", "spent": 7}, {"status": "passed", "spent": 3}]
        self.assertEqual(bench.summary(results)["spent"], 10)

    def test_the_pass_rate_ignores_what_was_not_run(self):
        results = [{"status": "passed", "spent": 1}, {"status": bench.STOPPED, "spent": 0}]
        self.assertEqual(bench.summary(results)["pass_rate"], 1.0)

    def test_an_empty_run_has_no_rate(self):
        self.assertIsNone(bench.summary([])["pass_rate"])


class ReadinessTests(unittest.TestCase):
    def test_the_seed_is_not_the_hundred(self):
        ready = bench.readiness()
        self.assertFalse(ready["ready"])
        self.assertEqual(ready["expected"], 100)

    def test_the_seed_says_how_many_are_missing(self):
        self.assertEqual(bench.readiness()["missing"], 100 - len(bench.SEED_TASKS))

    def test_every_seed_task_is_valid(self):
        for item in bench.SEED_TASKS:
            bench.validate_task(item)

    def test_a_full_hundred_reads_as_ready(self):
        self.assertTrue(bench.readiness(hundred())["ready"])


if __name__ == "__main__":
    unittest.main()
