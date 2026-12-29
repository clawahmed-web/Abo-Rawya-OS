"""A program runs only if it is still the file that was checked."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import prelaunch_check

HASH = "a" * 64
OTHER = "b" * 64
NOW = 100000


def scan(**over):
    row = {"path": "/apps/tool.exe", "sha256": HASH, "size": 10, "at": NOW - 60}
    row.update(over)
    return row


def found(**over):
    row = {"sha256": HASH, "size": 10}
    row.update(over)
    return row


class AllowTests(unittest.TestCase):
    def test_the_same_file_is_allowed(self):
        self.assertTrue(prelaunch_check.check(scan(), found(), NOW)["ok"])

    def test_the_answer_carries_the_path(self):
        self.assertEqual(prelaunch_check.check(scan(), found(), NOW)["path"], "/apps/tool.exe")

    def test_the_answer_says_it_is_the_same_file(self):
        self.assertEqual(prelaunch_check.check(scan(), found(), NOW)["reason"], prelaunch_check.OK)

    def test_a_hash_in_capitals_matches(self):
        self.assertTrue(prelaunch_check.check(scan(), found(sha256=HASH.upper()), NOW)["ok"])

    def test_a_missing_size_on_the_found_side_is_not_a_refusal(self):
        self.assertTrue(prelaunch_check.check(scan(), {"sha256": HASH}, NOW)["ok"])


class RefusalTests(unittest.TestCase):
    def test_a_changed_hash_is_refused(self):
        self.assertFalse(prelaunch_check.check(scan(), found(sha256=OTHER), NOW)["ok"])

    def test_a_changed_hash_says_why(self):
        self.assertEqual(prelaunch_check.check(scan(), found(sha256=OTHER), NOW)["reason"], prelaunch_check.CHANGED)

    def test_a_changed_hash_reports_both_hashes(self):
        report = prelaunch_check.check(scan(), found(sha256=OTHER), NOW)
        self.assertEqual((report["was"], report["now"]), (HASH, OTHER))

    def test_a_missing_file_is_refused(self):
        self.assertFalse(prelaunch_check.check(scan(), None, NOW)["ok"])

    def test_a_missing_file_says_why(self):
        self.assertEqual(prelaunch_check.check(scan(), None, NOW)["reason"], prelaunch_check.MISSING)

    def test_a_changed_size_is_refused(self):
        self.assertEqual(prelaunch_check.check(scan(), found(size=11), NOW)["reason"], prelaunch_check.SIZE_CHANGED)

    def test_an_old_scan_is_refused(self):
        report = prelaunch_check.check(scan(at=NOW - 90000), found(), NOW)
        self.assertEqual(report["reason"], prelaunch_check.STALE)

    def test_an_old_scan_reports_its_age(self):
        report = prelaunch_check.check(scan(at=NOW - 90000), found(), NOW)
        self.assertEqual(report["age"], 90000)

    def test_a_scan_inside_the_limit_is_fine(self):
        self.assertTrue(prelaunch_check.check(scan(at=NOW - 100), found(), NOW)["ok"])

    def test_the_limit_can_be_shortened(self):
        report = prelaunch_check.check(scan(at=NOW - 500), found(), NOW, stale_after=100)
        self.assertEqual(report["reason"], prelaunch_check.STALE)

    def test_an_old_scan_is_refused_even_when_the_file_matches(self):
        report = prelaunch_check.check(scan(at=NOW - 90000), found(), NOW)
        self.assertFalse(report["ok"])


class ShapeTests(unittest.TestCase):
    def test_a_scan_needs_a_path(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(path="  "), found(), NOW)

    def test_a_scan_needs_a_hash(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(sha256="abc"), found(), NOW)

    def test_a_scan_needs_a_size(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(size=-1), found(), NOW)

    def test_a_scan_needs_a_time(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(at="yesterday"), found(), NOW)

    def test_a_found_hash_must_be_a_hash(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(), {"sha256": "nope"}, NOW)

    def test_now_must_be_a_number(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(), found(), "noon")

    def test_the_age_limit_must_be_positive(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(scan(), found(), NOW, stale_after=0)

    def test_something_that_is_not_a_scan_is_refused(self):
        with self.assertRaises(ValueError):
            prelaunch_check.check(["a"], found(), NOW)


if __name__ == "__main__":
    unittest.main()
