"""An install is done when the steps are there, not when the tool exits cleanly."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import install_log


def plan(steps=None, packages=None, size=100):
    return install_log.open_plan({"steps": steps or ["partition", "copy", "bootloader"],
                                  "packages": packages if packages is not None else ["grub"],
                                  "size_bytes": size})


def result(**outcomes):
    return {"steps": outcomes}


class PlanTests(unittest.TestCase):
    def test_a_plan_keeps_its_steps(self):
        self.assertEqual(plan()["steps"], ["partition", "copy", "bootloader"])

    def test_a_plan_keeps_its_packages(self):
        self.assertEqual(plan()["packages"], ["grub"])

    def test_a_plan_without_steps_is_refused(self):
        with self.assertRaises(ValueError):
            install_log.open_plan({"steps": []})

    def test_a_step_needs_a_name(self):
        with self.assertRaises(ValueError):
            install_log.open_plan({"steps": ["partition", "  "]})

    def test_a_repeated_step_is_refused(self):
        with self.assertRaises(ValueError):
            install_log.open_plan({"steps": ["copy", "copy"]})

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            install_log.open_plan({"steps": ["copy"], "size_bytes": -1})

    def test_a_plan_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            install_log.open_plan(["copy"])


class CloseTests(unittest.TestCase):
    def test_every_step_done_is_a_finished_install(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="done"))
        self.assertTrue(record["ok"])

    def test_a_finished_install_says_so(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="done"))
        self.assertEqual(record["reason"], install_log.DONE)

    def test_a_missing_step_is_not_finished(self):
        record = install_log.close(plan(), result(partition="done", copy="done"))
        self.assertFalse(record["ok"])

    def test_a_missing_step_is_named(self):
        record = install_log.close(plan(), result(partition="done", copy="done"))
        self.assertEqual(record["missing"], ["bootloader"])

    def test_a_failed_step_is_not_finished(self):
        record = install_log.close(plan(), result(partition="done", copy="failed", bootloader="done"))
        self.assertFalse(record["ok"])

    def test_a_skipped_step_stays_visible(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="skipped"))
        self.assertEqual(record["skipped"], ["bootloader"])

    def test_a_skipped_step_does_not_block_the_install(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="skipped"))
        self.assertTrue(record["ok"])

    def test_no_plan_means_no_record(self):
        record = install_log.close(None, result(partition="done"))
        self.assertFalse(record["ok"])

    def test_no_plan_says_why(self):
        self.assertEqual(install_log.close(None, result())["reason"], install_log.NO_PLAN)

    def test_the_record_counts_the_planned_steps(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="done"))
        self.assertEqual(record["steps_planned"], 3)

    def test_the_record_keeps_the_packages(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="done"))
        self.assertEqual(record["packages"], ["grub"])

    def test_a_result_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            install_log.close(plan(), ["done"])

    def test_a_result_without_step_outcomes_is_refused(self):
        with self.assertRaises(ValueError):
            install_log.close(plan(), {"steps": "all good"})


class LineTests(unittest.TestCase):
    def test_the_line_counts_what_happened(self):
        record = install_log.close(plan(), result(partition="done", copy="done", bootloader="skipped"))
        line = install_log.line(record)
        self.assertIn("نجح 2", line)
        self.assertIn("اتخطّى 1", line)

    def test_the_line_says_when_it_is_not_finished(self):
        record = install_log.close(plan(), result(partition="done"))
        self.assertIn(install_log.INCOMPLETE, install_log.line(record))

    def test_a_line_needs_a_record(self):
        with self.assertRaises(ValueError):
            install_log.line({"steps": []})


if __name__ == "__main__":
    unittest.main()
