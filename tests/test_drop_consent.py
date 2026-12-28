"""A dropped file is looked at first, approved once, and a delete goes to the bin."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import drop_consent as consent


class AskTests(unittest.TestCase):
    def test_a_preview_does_not_need_approval(self):
        self.assertFalse(consent.ask("preview", "/home/a.pdf")["needs_approval"])

    def test_reading_needs_approval(self):
        self.assertTrue(consent.ask("read", "/home/a.pdf")["needs_approval"])

    def test_deleting_needs_approval(self):
        self.assertTrue(consent.ask("delete", "/home/a.pdf")["needs_approval"])

    def test_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            consent.ask("print", "/home/a.pdf")

    def test_a_file_without_a_path_is_refused(self):
        with self.assertRaises(ValueError):
            consent.ask("read", "  ")

    def test_the_question_carries_the_path_it_is_about(self):
        self.assertEqual(consent.ask("read", "/home/a.pdf")["path"], "/home/a.pdf")


class AnswerTests(unittest.TestCase):
    def test_a_yes_to_reading_is_ok(self):
        self.assertEqual(consent.answer("read", "/home/a.pdf", True)["state"], consent.OK)

    def test_a_no_is_refused(self):
        self.assertEqual(consent.answer("read", "/home/a.pdf", False)["state"], consent.REFUSED)

    def test_a_no_keeps_the_file_out_of_reach(self):
        grant = consent.answer("read", "/home/a.pdf", False)
        self.assertFalse(consent.covers(grant, "read", "/home/a.pdf"))

    def test_a_delete_goes_to_the_bin(self):
        grant = consent.answer("delete", "/home/a.pdf", True)
        self.assertTrue(grant["trash"])

    def test_a_delete_says_how_long_it_can_come_back(self):
        self.assertEqual(consent.answer("delete", "/home/a.pdf", True)["recoverable_days"],
                         consent.TRASH_DAYS)

    def test_a_reading_yes_is_not_a_delete_yes(self):
        grant = consent.answer("read", "/home/a.pdf", True)
        self.assertFalse(consent.covers(grant, "delete", "/home/a.pdf"))

    def test_an_answer_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            consent.answer("read", "/home/a.pdf", "sure")

    def test_an_answer_about_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            consent.answer("print", "/home/a.pdf", True)


class CoversTests(unittest.TestCase):
    def test_the_same_action_on_the_same_file_is_covered(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertTrue(consent.covers(grant, "read", "/home/a.pdf", 20))

    def test_another_file_is_not_covered(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertFalse(consent.covers(grant, "read", "/home/b.pdf", 20))

    def test_a_folder_is_not_covered_by_a_file_answer(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertFalse(consent.covers(grant, "read", "/home", 20))

    def test_an_old_answer_is_not_covered(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertFalse(consent.covers(grant, "read", "/home/a.pdf",
                                       10 + consent.GRANT_SECONDS + 1))

    def test_an_answer_is_covered_at_its_last_second(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertTrue(consent.covers(grant, "read", "/home/a.pdf",
                                       10 + consent.GRANT_SECONDS))

    def test_an_answer_without_a_time_is_covered(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertTrue(consent.covers(grant, "read", "/home/a.pdf"))

    def test_a_time_before_the_answer_is_refused(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        with self.assertRaises(ValueError):
            consent.covers(grant, "read", "/home/a.pdf", 5)

    def test_an_answer_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            consent.covers("yes", "read", "/home/a.pdf")


class AllowedTests(unittest.TestCase):
    def test_allowed_says_yes_in_words(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertTrue(consent.allowed(grant, "read", "/home/a.pdf", 12)["allowed"])

    def test_allowed_says_no_in_words(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertFalse(consent.allowed(grant, "read", "/home/b.pdf", 12)["allowed"])

    def test_allowed_reports_a_refusal_as_refused(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertEqual(consent.allowed(grant, "read", "/home/b.pdf", 12)["state"],
                         consent.REFUSED)


class StaleTests(unittest.TestCase):
    def test_a_fresh_answer_is_not_stale(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertFalse(consent.stale(grant, 20))

    def test_an_old_answer_is_stale(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        self.assertTrue(consent.stale(grant, 10 + consent.GRANT_SECONDS + 1))

    def test_a_time_before_the_answer_is_refused(self):
        grant = consent.answer("read", "/home/a.pdf", True, at=10)
        with self.assertRaises(ValueError):
            consent.stale(grant, 9)


class DescribeTests(unittest.TestCase):
    def test_a_yes_is_reported(self):
        self.assertTrue(consent.describe(consent.answer("read", "/home/a.pdf", True)).startswith("Done:"))

    def test_a_no_is_reported(self):
        self.assertTrue(consent.describe(consent.answer("read", "/home/a.pdf", False)).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            consent.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
