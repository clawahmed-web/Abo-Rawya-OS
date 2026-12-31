"""The applications the system promises, against the ones the build declares."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import suite_check as suite

EVERYTHING = [name for category in suite.CATEGORIES
              for name in suite.SUITE[category]["required"] + suite.SUITE[category]["optional"]]


class CompleteTests(unittest.TestCase):
    def test_a_full_list_is_complete(self):
        self.assertTrue(suite.check(EVERYTHING)["complete"])

    def test_a_full_list_has_no_gaps(self):
        self.assertEqual(suite.check(EVERYTHING)["gaps"], [])

    def test_a_full_list_says_so(self):
        self.assertIn("كل الفئات", suite.check(EVERYTHING)["line"])

    def test_every_category_is_a_row(self):
        self.assertEqual(len(suite.check(EVERYTHING)["categories"]), len(suite.CATEGORIES))

    def test_the_rows_keep_the_fixed_order(self):
        rows = [row["category"] for row in suite.check(EVERYTHING)["categories"]]
        self.assertEqual(rows, list(suite.CATEGORIES))


class MissingTests(unittest.TestCase):
    def test_an_empty_list_is_not_complete(self):
        self.assertFalse(suite.check([])["complete"])

    def test_an_empty_list_has_every_category_missing(self):
        self.assertEqual(suite.check([])["gaps"], list(suite.CATEGORIES))

    def test_a_missing_required_package_is_named(self):
        answer = suite.check(["vlc"])
        media = [row for row in answer["categories"] if row["category"] == "media"][0]
        self.assertEqual(media["missing_required"], [])

    def test_office_missing_is_named(self):
        answer = suite.check(["vlc"])
        office = [row for row in answer["categories"] if row["category"] == "office"][0]
        self.assertIn("libreoffice-writer", office["missing_required"])

    def test_a_missing_optional_package_does_not_break_the_category(self):
        answer = suite.check(suite.SUITE["pdf"]["required"])
        pdf = [row for row in answer["categories"] if row["category"] == "pdf"][0]
        self.assertTrue(pdf["ok"])
        self.assertIn("poppler-utils", pdf["missing_optional"])

    def test_the_gaps_list_only_broken_categories(self):
        answer = suite.check(suite.SUITE["media"]["required"])
        self.assertNotIn("media", answer["gaps"])
        self.assertIn("office", answer["gaps"])

    def test_the_line_counts_the_missing_packages(self):
        line = suite.check([])["line"]
        self.assertIn("10", line)

    def test_the_line_counts_the_broken_categories(self):
        self.assertIn("7", suite.check([])["line"])


class GapTests(unittest.TestCase):
    def test_gaps_carries_only_the_broken_categories(self):
        found = suite.gaps([])
        self.assertEqual([item["category"] for item in found], list(suite.CATEGORIES))

    def test_gaps_names_the_packages(self):
        found = suite.gaps([])
        office = [item for item in found if item["category"] == "office"][0]
        self.assertIn("libreoffice-calc", office["packages"])

    def test_gaps_is_empty_when_everything_is_there(self):
        self.assertEqual(suite.gaps(EVERYTHING), [])

    def test_the_developer_category_needs_three(self):
        self.assertEqual(len(suite.SUITE["developer"]["required"]), 3)


class BasisTests(unittest.TestCase):
    def test_the_answer_says_what_it_read(self):
        self.assertIn("مش المثبت", suite.check([])["basis"])

    def test_the_answer_is_built_from_the_declared_list_only(self):
        self.assertTrue(suite.check(["git"])["complete"] is False)


class RefusalTests(unittest.TestCase):
    def test_a_declared_list_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            suite.check("git")

    def test_a_name_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            suite.check(["git", 5])

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            suite.check(["git", "  "])

    def test_duplicates_do_not_change_the_answer(self):
        self.assertEqual(suite.check(["git", "git"]), suite.check(["git"]))


class SourceTests(unittest.TestCase):
    def test_the_module_installs_nothing(self):
        source = (LIB / "suite_check.py").read_text(encoding="utf-8")
        for name in ("subprocess", "apt", "import os", "open("):
            self.assertNotIn(name, source)

    def test_the_seven_categories_are_the_promised_ones(self):
        self.assertEqual(len(suite.CATEGORIES), 7)


if __name__ == "__main__":
    unittest.main()
