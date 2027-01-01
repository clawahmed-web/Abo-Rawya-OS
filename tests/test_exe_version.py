"""Only the exact version that was reviewed may run."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import exe_version as version  # noqa: E402


class NormalizeTests(unittest.TestCase):
    def test_two_parts_become_four(self):
        self.assertEqual(version.normalize("1.4"), (1, 4, 0, 0))

    def test_four_parts_are_kept(self):
        self.assertEqual(version.normalize("10.2.3.4"), (10, 2, 3, 4))

    def test_spaces_around_the_number_are_ignored(self):
        self.assertEqual(version.normalize("  2.0 "), (2, 0, 0, 0))

    def test_a_single_part_is_refused(self):
        with self.assertRaises(ValueError):
            version.normalize("7")

    def test_five_parts_are_refused(self):
        with self.assertRaises(ValueError):
            version.normalize("1.2.3.4.5")

    def test_a_letter_in_the_version_is_refused(self):
        with self.assertRaises(ValueError):
            version.normalize("1.4b")

    def test_an_empty_version_is_refused(self):
        with self.assertRaises(ValueError):
            version.normalize("  ")

    def test_a_number_is_not_a_version_string(self):
        with self.assertRaises(ValueError):
            version.normalize(1.4)


class CompareTests(unittest.TestCase):
    def test_the_same_version_written_differently_is_the_same(self):
        self.assertEqual(version.compare("1.4", "1.4.0.0"), version.SAME)

    def test_a_bigger_last_part_is_newer(self):
        self.assertEqual(version.compare("1.4.3", "1.4.2"), version.NEWER)

    def test_a_smaller_first_part_is_older(self):
        self.assertEqual(version.compare("0.9.9", "1.0"), version.OLDER)

    def test_a_newer_middle_part_wins_over_an_older_last_one(self):
        self.assertEqual(version.compare("1.5.0", "1.4.9"), version.NEWER)

    def test_numbers_compare_as_numbers_not_text(self):
        self.assertEqual(version.compare("1.10", "1.9"), version.NEWER)


class VerdictTests(unittest.TestCase):
    def test_the_exact_version_is_allowed(self):
        answer = version.verdict("app.exe", "1.4.2", "1.4.2")
        self.assertTrue(answer["allowed"])

    def test_a_newer_version_is_refused(self):
        answer = version.verdict("app.exe", "1.4.3", "1.4.2")
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["verdict"], version.NEWER)

    def test_an_older_version_is_refused(self):
        answer = version.verdict("app.exe", "1.4.1", "1.4.2")
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["verdict"], version.OLDER)

    def test_a_missing_version_is_refused(self):
        answer = version.verdict("app.exe", None, "1.4.2")
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["verdict"], "missing")

    def test_an_empty_version_is_refused(self):
        self.assertFalse(version.verdict("app.exe", "  ", "1.4.2")["allowed"])

    def test_the_two_numbers_are_named_when_it_differs(self):
        answer = version.verdict("app.exe", "1.4.3", "1.4.2")
        self.assertIn("1.4.3", answer["reason"])
        self.assertIn("1.4.2", answer["reason"])

    def test_the_expected_version_is_kept(self):
        self.assertEqual(version.verdict("app.exe", "1.4.3", "1.4.2")["expected"], "1.4.2")

    def test_a_file_needs_a_name(self):
        with self.assertRaises(ValueError):
            version.verdict("  ", "1.4", "1.4")

    def test_a_broken_expected_version_is_refused(self):
        with self.assertRaises(ValueError):
            version.verdict("app.exe", "1.4", "latest")


class DescribeTests(unittest.TestCase):
    def test_the_line_names_the_file(self):
        self.assertIn("app.exe", version.describe(version.verdict("app.exe", "1.4", "1.4")))

    def test_a_description_needs_a_verdict(self):
        with self.assertRaises(ValueError):
            version.describe({})


if __name__ == "__main__":
    unittest.main()
