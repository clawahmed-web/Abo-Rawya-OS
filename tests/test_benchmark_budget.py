"""The benchmark stops at its own cap and leaves the rest of the day to the chat."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import benchmark_budget

MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"


class Ask(object):
    def __init__(self, neurons=9.3, ok=True, problem=None):
        self.calls = []
        self.neurons = neurons
        self.ok = ok
        self.problem = problem

    def __call__(self, model, task):
        self.calls.append(task)
        if self.problem:
            raise self.problem
        return {"ok": self.ok, "neurons": self.neurons, "ms": 7000}


def tasks(n=10):
    return ["task-{}".format(i) for i in range(n)]


class BudgetTests(unittest.TestCase):
    def test_a_new_budget_has_spent_nothing(self):
        self.assertEqual(benchmark_budget.Budget(cap=100).spent, 0.0)

    def test_the_remaining_starts_at_the_cap(self):
        self.assertEqual(benchmark_budget.Budget(cap=100).remaining(), 100.0)

    def test_spending_is_added_up(self):
        budget = benchmark_budget.Budget(cap=100)
        budget.spend(9.3)
        budget.spend(0.7)
        self.assertAlmostEqual(budget.spent, 10.0)

    def test_the_remaining_never_goes_negative(self):
        budget = benchmark_budget.Budget(cap=5)
        budget.spend(50)
        self.assertEqual(budget.remaining(), 0.0)

    def test_a_negative_cost_is_refused(self):
        with self.assertRaises(ValueError):
            benchmark_budget.Budget(cap=100).spend(-1)

    def test_a_cap_must_be_a_whole_number(self):
        with self.assertRaises(ValueError):
            benchmark_budget.Budget(cap=0)

    def test_the_default_cap_leaves_the_chat_most_of_the_day(self):
        self.assertEqual(benchmark_budget.Budget().cap, benchmark_budget.BENCHMARK_CAP)
        self.assertLess(benchmark_budget.BENCHMARK_CAP, 10000)

    def test_an_expected_cost_is_used_before_anything_is_spent(self):
        budget = benchmark_budget.Budget(cap=10, expected_cost=9)
        self.assertTrue(budget.allows())
        self.assertFalse(benchmark_budget.Budget(cap=10, expected_cost=11).allows())

    def test_a_known_cost_decides_on_its_own(self):
        budget = benchmark_budget.Budget(cap=10)
        self.assertTrue(budget.allows(9))
        self.assertFalse(budget.allows(11))

    def test_the_average_is_none_before_the_first_task(self):
        self.assertIsNone(benchmark_budget.Budget(cap=10).average())


class RunTests(unittest.TestCase):
    def test_every_task_runs_when_the_cap_is_loose(self):
        report = benchmark_budget.run(tasks(5), benchmark_budget.Budget(cap=1000), Ask(), MODEL)
        self.assertEqual(report["ran"], 5)

    def test_the_run_stops_before_crossing_the_cap(self):
        report = benchmark_budget.run(tasks(10), benchmark_budget.Budget(cap=30), Ask(), MODEL)
        self.assertEqual(report["ran"], 3)
        self.assertLessEqual(report["spent"], 30)

    def test_the_rest_of_the_tasks_are_counted_as_skipped(self):
        report = benchmark_budget.run(tasks(10), benchmark_budget.Budget(cap=30), Ask(), MODEL)
        self.assertEqual(report["skipped_count"], 7)

    def test_a_stopped_run_says_why(self):
        report = benchmark_budget.run(tasks(10), benchmark_budget.Budget(cap=30), Ask(), MODEL)
        self.assertEqual(report["stopped"], benchmark_budget.STOPPED_AT_CAP)

    def test_a_finished_run_has_no_stop_reason(self):
        report = benchmark_budget.run(tasks(3), benchmark_budget.Budget(cap=1000), Ask(), MODEL)
        self.assertIsNone(report["stopped"])

    def test_the_report_carries_what_it_spent(self):
        report = benchmark_budget.run(tasks(3), benchmark_budget.Budget(cap=1000), Ask(), MODEL)
        self.assertAlmostEqual(report["spent"], 27.9)

    def test_the_report_carries_what_is_left(self):
        report = benchmark_budget.run(tasks(3), benchmark_budget.Budget(cap=1000), Ask(), MODEL)
        self.assertAlmostEqual(report["remaining"], 972.1)

    def test_a_failed_task_is_recorded_and_the_run_moves_on(self):
        report = benchmark_budget.run(tasks(3), benchmark_budget.Budget(cap=1000), Ask(problem=OSError("boom")), MODEL)
        self.assertEqual(report["ran"], 3)
        self.assertFalse(report["done"][0]["ok"])

    def test_a_refused_answer_is_recorded_as_not_ok(self):
        report = benchmark_budget.run(tasks(1), benchmark_budget.Budget(cap=1000), Ask(ok=False), MODEL)
        self.assertFalse(report["done"][0]["ok"])

    def test_an_answer_that_is_not_a_report_is_recorded(self):
        def ask(model, task):
            return "just text"
        report = benchmark_budget.run(tasks(1), benchmark_budget.Budget(cap=1000), ask, MODEL)
        self.assertFalse(report["done"][0]["ok"])

    def test_nothing_is_retried(self):
        ask = Ask()
        benchmark_budget.run(tasks(4), benchmark_budget.Budget(cap=1000), ask, MODEL)
        self.assertEqual(len(ask.calls), 4)

    def test_an_empty_task_list_runs_nothing(self):
        report = benchmark_budget.run([], benchmark_budget.Budget(cap=100), Ask(), MODEL)
        self.assertEqual(report["ran"], 0)

    def test_tasks_must_be_a_list(self):
        with self.assertRaises(ValueError):
            benchmark_budget.run("one task", benchmark_budget.Budget(cap=100), Ask(), MODEL)

    def test_a_run_needs_a_budget(self):
        with self.assertRaises(ValueError):
            benchmark_budget.run(tasks(1), {"cap": 100}, Ask(), MODEL)

    def test_a_run_needs_something_to_ask(self):
        with self.assertRaises(ValueError):
            benchmark_budget.run(tasks(1), benchmark_budget.Budget(cap=100), None, MODEL)


if __name__ == "__main__":
    unittest.main()
