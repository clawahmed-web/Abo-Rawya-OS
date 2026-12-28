"""A guest's share must be judged from what it used, and a change must keep the host roomy."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from vm_resource_fit import (ATTENTION, HOST_RESERVE_MIB, MAX_STEAL_PERCENT, OK, REFUSE,
                             describe, judge_sample, plan_change)

HOST = {"total_mib": 16384, "free_mib": 12000, "cpus": 8}
CURRENT = {"ram_mib": 8192, "vcpus": 4}


class SampleTests(unittest.TestCase):
    def sample(self, **changes):
        base = {"allocated_mib": 8192, "peak_used_mib": 6000, "steal_percent": 0}
        base.update(changes)
        return base

    def test_a_comfortable_guest_is_ok(self):
        result = judge_sample(self.sample())
        self.assertEqual(result["state"], OK)
        self.assertEqual(result["used_percent"], 73)

    def test_a_squeezed_guest_needs_more_memory(self):
        result = judge_sample(self.sample(peak_used_mib=7800))
        self.assertEqual(result["state"], ATTENTION)
        self.assertTrue(any("give it more" in reason for reason in result["reasons"]))

    def test_a_guest_using_more_than_its_share_is_reported(self):
        result = judge_sample(self.sample(peak_used_mib=9000))
        self.assertEqual(result["state"], ATTENTION)
        self.assertTrue(any("more than its share" in reason for reason in result["reasons"]))

    def test_a_guest_with_spare_memory_is_told_so(self):
        result = judge_sample(self.sample(peak_used_mib=1000))
        self.assertEqual(result["state"], OK)
        self.assertTrue(any("give some back" in reason for reason in result["reasons"]))

    def test_steal_marks_the_sample(self):
        result = judge_sample(self.sample(steal_percent=MAX_STEAL_PERCENT + 1))
        self.assertEqual(result["state"], ATTENTION)
        self.assertTrue(any("held the guest back" in reason for reason in result["reasons"]))

    def test_steal_at_the_limit_is_still_ok(self):
        self.assertEqual(judge_sample(self.sample(steal_percent=MAX_STEAL_PERCENT))["state"], OK)

    def test_missing_number_is_refused(self):
        with self.assertRaises(ValueError):
            judge_sample({"allocated_mib": 8192})

    def test_fraction_is_refused(self):
        with self.assertRaises(ValueError):
            judge_sample(self.sample(peak_used_mib=6000.5))

    def test_boolean_is_not_a_number(self):
        with self.assertRaises(ValueError):
            judge_sample(self.sample(steal_percent=True))

    def test_non_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            judge_sample([1, 2, 3])


class ChangeTests(unittest.TestCase):
    def test_growing_inside_the_host_is_allowed(self):
        result = plan_change(HOST, CURRENT, {"ram_mib": 10240, "vcpus": 6})
        self.assertEqual(result["state"], OK)
        self.assertEqual(result["host_left_mib"], 12000 + 8192 - 10240)
        self.assertTrue(any("grows by" in reason for reason in result["reasons"]))

    def test_giving_memory_back_is_allowed_and_named(self):
        result = plan_change(HOST, CURRENT, {"ram_mib": 6144, "vcpus": 4})
        self.assertEqual(result["state"], OK)
        self.assertTrue(any("gives back" in reason for reason in result["reasons"]))

    def test_growing_past_the_host_reserve_is_refused(self):
        result = plan_change(HOST, CURRENT, {"ram_mib": 20000, "vcpus": 4})
        self.assertEqual(result["state"], REFUSE)

    def test_the_reserve_boundary_is_exact(self):
        free = HOST["free_mib"] + CURRENT["ram_mib"] - HOST_RESERVE_MIB
        result = plan_change(HOST, CURRENT, {"ram_mib": free, "vcpus": 4})
        self.assertEqual(result["state"], OK)
        self.assertEqual(result["host_left_mib"], HOST_RESERVE_MIB)

    def test_too_few_vcpus_is_refused(self):
        self.assertEqual(plan_change(HOST, CURRENT, {"ram_mib": 8192, "vcpus": 1})["state"], REFUSE)

    def test_too_little_memory_is_refused(self):
        self.assertEqual(plan_change(HOST, CURRENT, {"ram_mib": 2048, "vcpus": 4})["state"], REFUSE)

    def test_all_host_cpus_is_refused(self):
        result = plan_change(HOST, CURRENT, {"ram_mib": 8192, "vcpus": HOST["cpus"]})
        self.assertEqual(result["state"], REFUSE)
        self.assertTrue(any("CPU of its own" in reason for reason in result["reasons"]))

    def test_unknown_host_shape_is_refused(self):
        with self.assertRaises(ValueError):
            plan_change({"total_mib": 16384}, CURRENT, {"ram_mib": 8192, "vcpus": 4})

    def test_non_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            plan_change(HOST, None, {"ram_mib": 8192, "vcpus": 4})


class DescribeTests(unittest.TestCase):
    def test_ok_sentence(self):
        self.assertTrue(describe(judge_sample({"allocated_mib": 8192, "peak_used_mib": 6000,
                                               "steal_percent": 0})).startswith("It fits"))

    def test_refused_sentence(self):
        self.assertTrue(describe(plan_change(HOST, CURRENT, {"ram_mib": 30000,
                                                             "vcpus": 4})).startswith("Refused"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "great"})


if __name__ == "__main__":
    unittest.main()
