"""The hundred tasks are a hundred, they are distinct, and no answer passes by luck."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import benchmark_tasks
import engine_benchmark as bench


class ShapeTests(unittest.TestCase):
    def test_there_are_a_hundred(self):
        self.assertEqual(len(benchmark_tasks.TASKS), 100)

    def test_the_harness_accepts_them(self):
        self.assertEqual(len(bench.validate_tasks(benchmark_tasks.TASKS)), 100)

    def test_the_harness_reads_the_list_as_ready(self):
        self.assertTrue(bench.readiness(benchmark_tasks.TASKS)["ready"])

    def test_every_task_has_its_own_id(self):
        ids = [task["id"] for task in benchmark_tasks.TASKS]
        self.assertEqual(len(set(ids)), 100)

    def test_every_prompt_is_its_own(self):
        prompts = [task["prompt"] for task in benchmark_tasks.TASKS]
        self.assertEqual(len(set(prompts)), 100)


class NoFreePassTests(unittest.TestCase):
    def test_every_task_carries_a_phrase_it_must_contain(self):
        for task in benchmark_tasks.TASKS:
            kinds = [check["kind"] for check in task["checks"]]
            self.assertIn("contains", kinds, task["id"])

    def test_no_task_passes_on_an_empty_answer(self):
        for task in benchmark_tasks.TASKS:
            self.assertFalse(bench.score(task, "")["passed"], task["id"])

    def test_no_task_passes_on_a_vague_answer(self):
        for task in benchmark_tasks.TASKS:
            self.assertFalse(bench.score(task, "حاجة عامة ملهاش علاقة")["passed"], task["id"])

    def test_a_right_answer_can_pass(self):
        right = {"t001": "المشروع اسمه أبو راوي أو إس",
                 "t051": "الناتج 43",
                 "t061": "الأمر mkdir بيعمل فولدر جديد",
                 "t031": "I am going to work tomorrow"}
        for task in benchmark_tasks.TASKS:
            if task["id"] in right:
                self.assertTrue(bench.score(task, right[task["id"]])["passed"], task["id"])

    def test_the_negative_tasks_refuse_the_forbidden_word(self):
        task = [item for item in benchmark_tasks.TASKS if item["id"] == "t091"][0]
        self.assertFalse(bench.score(task, "بحب القهوة والشاي")["passed"])


class CoverageTests(unittest.TestCase):
    def test_the_arithmetic_tasks_expect_their_number(self):
        for task in benchmark_tasks.TASKS:
            if task["id"] in ("t051", "t052", "t053", "t054"):
                self.assertEqual(task["checks"][0]["kind"], "contains")

    def test_the_english_tasks_ask_for_english(self):
        english = [task for task in benchmark_tasks.TASKS
                   if any(check["kind"] == "is_arabic" and check["value"] is False
                          for check in task["checks"])]
        self.assertEqual(len(english), 10)

    def test_the_arabic_tasks_ask_for_arabic(self):
        arabic = [task for task in benchmark_tasks.TASKS
                  if any(check["kind"] == "is_arabic" and check["value"] is True
                         for check in task["checks"])]
        self.assertGreaterEqual(len(arabic), 10)

    def test_the_tasks_come_in_ten_groups_of_ten(self):
        groups = {}
        for task in benchmark_tasks.TASKS:
            group = (int(task["id"][1:]) - 1) // 10
            groups[group] = groups.get(group, 0) + 1
        self.assertEqual(len(groups), 10)
        self.assertEqual(set(groups.values()), {10})


if __name__ == "__main__":
    unittest.main()
