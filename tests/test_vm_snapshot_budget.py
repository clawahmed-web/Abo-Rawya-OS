"""A guest snapshot must be refused before it can fill the host disk."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from vm_snapshot_budget import (ALLOW, MAX_SNAPSHOTS, REFUSE, RESERVE_GIB,
                                describe_decision, snapshot_decision)


class AllowTests(unittest.TestCase):
    def test_room_for_one_snapshot(self):
        result = snapshot_decision(disk_gib=128, used_gib=40, snapshots=0, free_gib=200)
        self.assertEqual(result["state"], ALLOW)
        self.assertEqual(result["estimate_gib"], 40)
        self.assertEqual(result["need_gib"], 40 + RESERVE_GIB)
        self.assertEqual(result["headroom_gib"], 200 - 40 - RESERVE_GIB)

    def test_small_usage_still_reserves_a_growth_floor(self):
        result = snapshot_decision(disk_gib=200, used_gib=2, snapshots=0, free_gib=200)
        self.assertEqual(result["estimate_gib"], 20)
        self.assertEqual(result["state"], ALLOW)

    def test_exact_fit_is_allowed(self):
        result = snapshot_decision(disk_gib=100, used_gib=30, snapshots=1, free_gib=50)
        self.assertEqual(result["state"], ALLOW)
        self.assertEqual(result["headroom_gib"], 0)


class RefuseTests(unittest.TestCase):
    def test_not_enough_free_space_is_refused_with_numbers(self):
        result = snapshot_decision(disk_gib=128, used_gib=60, snapshots=0, free_gib=70)
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("only 70 GiB", result["reason"])
        self.assertLess(result["headroom_gib"], 0)

    def test_one_gib_short_is_refused(self):
        result = snapshot_decision(disk_gib=100, used_gib=30, snapshots=0, free_gib=49)
        self.assertEqual(result["state"], REFUSE)

    def test_snapshot_limit_is_enforced_before_space(self):
        result = snapshot_decision(disk_gib=100, used_gib=30, snapshots=MAX_SNAPSHOTS,
                                   free_gib=1000)
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("limit", result["reason"])

    def test_custom_limit_is_honoured(self):
        result = snapshot_decision(disk_gib=100, used_gib=10, snapshots=2, free_gib=1000,
                                   max_snapshots=2)
        self.assertEqual(result["state"], REFUSE)


class InputTests(unittest.TestCase):
    def test_disk_size_outside_the_supported_range_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=32, used_gib=1, snapshots=0, free_gib=100)
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=1024, used_gib=1, snapshots=0, free_gib=100)

    def test_used_cannot_exceed_the_disk(self):
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=100, used_gib=101, snapshots=0, free_gib=100)

    def test_negative_free_space_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=100, used_gib=10, snapshots=0, free_gib=-1)

    def test_fractional_numbers_are_refused(self):
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=100.5, used_gib=10, snapshots=0, free_gib=100)

    def test_boolean_is_not_a_number(self):
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=100, used_gib=10, snapshots=True, free_gib=100)

    def test_reserve_is_part_of_the_check(self):
        with self.assertRaises(ValueError):
            snapshot_decision(disk_gib=100, used_gib=10, snapshots=0, free_gib=100,
                              reserve_gib=-1)


class DescribeTests(unittest.TestCase):
    def test_allowed_sentence_names_the_room_left(self):
        result = snapshot_decision(disk_gib=128, used_gib=40, snapshots=0, free_gib=200)
        self.assertIn("140 GiB free", describe_decision(result))

    def test_refused_sentence_carries_the_reason(self):
        result = snapshot_decision(disk_gib=128, used_gib=60, snapshots=0, free_gib=70)
        self.assertTrue(describe_decision(result).startswith("Refused:"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe_decision({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
