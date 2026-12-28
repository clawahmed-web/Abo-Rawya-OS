"""A prefix copy must fit, and a restore must never land on a prefix in use."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from wine_prefix_backup import (ALLOW, KEEP_BACKUPS, REFUSE, RESERVE_MIB, backup_plan,
                                describe, restore_plan)

BACKUP = {"complete": True, "missing": []}


class BackupTests(unittest.TestCase):
    def test_a_copy_that_fits_is_allowed(self):
        result = backup_plan(prefix_mib=600, free_mib=5000, kept=0)
        self.assertEqual(result["state"], ALLOW)
        self.assertEqual(result["need_mib"], 600 + RESERVE_MIB)
        self.assertEqual(result["headroom_mib"], 5000 - 600 - RESERVE_MIB)

    def test_the_reserve_is_part_of_the_check(self):
        result = backup_plan(prefix_mib=600, free_mib=600, kept=0)
        self.assertEqual(result["state"], REFUSE)

    def test_exact_fit_is_allowed(self):
        self.assertEqual(backup_plan(prefix_mib=600, free_mib=600 + RESERVE_MIB, kept=0)["state"],
                         ALLOW)

    def test_the_copy_limit_is_enforced(self):
        result = backup_plan(prefix_mib=600, free_mib=9000, kept=KEEP_BACKUPS)
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("limit", result["reasons"][0])

    def test_a_custom_limit_is_honoured(self):
        self.assertEqual(backup_plan(prefix_mib=600, free_mib=9000, kept=2, limit=2)["state"],
                         REFUSE)

    def test_an_empty_prefix_is_refused(self):
        with self.assertRaises(ValueError):
            backup_plan(prefix_mib=0, free_mib=9000, kept=0)

    def test_a_fraction_is_refused(self):
        with self.assertRaises(ValueError):
            backup_plan(prefix_mib=600.5, free_mib=9000, kept=0)

    def test_a_boolean_is_not_a_size(self):
        with self.assertRaises(ValueError):
            backup_plan(prefix_mib=600, free_mib=9000, kept=True)


class RestoreTests(unittest.TestCase):
    def test_a_complete_copy_onto_an_empty_place_is_allowed(self):
        result = restore_plan(BACKUP, {"exists": False, "in_use": False})
        self.assertEqual(result["state"], ALLOW)
        self.assertTrue(result["steps"])

    def test_an_incomplete_copy_is_refused_and_names_what_is_missing(self):
        result = restore_plan({"complete": False, "missing": ["drive_c/users"]},
                              {"exists": False, "in_use": False})
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("drive_c/users", result["reasons"][0])

    def test_an_unverified_copy_is_refused(self):
        result = restore_plan({"complete": None}, {"exists": False, "in_use": False})
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("never verified", result["reasons"][0])

    def test_a_prefix_in_use_is_refused(self):
        result = restore_plan(BACKUP, {"exists": True, "in_use": True})
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("still running", result["reasons"][0])

    def test_replacing_an_existing_prefix_needs_agreement(self):
        result = restore_plan(BACKUP, {"exists": True, "in_use": False})
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("agreement", result["reasons"][0])

    def test_replacing_with_agreement_keeps_the_old_one_first(self):
        result = restore_plan(BACKUP, {"exists": True, "in_use": False},
                              consent_to_replace=True)
        self.assertEqual(result["state"], ALLOW)
        self.assertTrue(any("keep the current prefix" in step for step in result["steps"]))

    def test_running_application_wins_over_agreement(self):
        result = restore_plan(BACKUP, {"exists": True, "in_use": True}, consent_to_replace=True)
        self.assertEqual(result["state"], REFUSE)

    def test_non_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            restore_plan(BACKUP, None)


class DescribeTests(unittest.TestCase):
    def test_allowed_sentence(self):
        self.assertTrue(describe(backup_plan(600, 5000, 0)).startswith("Allowed"))

    def test_refused_sentence(self):
        self.assertTrue(describe(backup_plan(600, 100, 0)).startswith("Refused"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "fine"})


if __name__ == "__main__":
    unittest.main()
