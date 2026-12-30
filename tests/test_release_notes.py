"""Release notes that say what changed and what is still wrong."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import release_notes as notes


FEATURE = {"text": "سجل قياس الألعاب", "ref": "P318"}
FIX = {"text": "نيورونات كسرية", "ref": "PR #181"}
ISSUE = {"text": "الرسم في Qt لسه", "ref": "P331"}


class VersionTests(unittest.TestCase):
    def test_a_plain_version_is_accepted(self):
        self.assertEqual(notes.note("1.4")["version"], "1.4")

    def test_a_three_part_version_is_accepted(self):
        self.assertEqual(notes.note("1.4.2")["version"], "1.4.2")

    def test_a_version_with_a_letter_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("v1.4")

    def test_an_empty_version_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("  ")

    def test_a_version_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note(1.4)


class ChannelTests(unittest.TestCase):
    def test_beta_is_the_default(self):
        self.assertEqual(notes.note("1.4")["channel"], "beta")

    def test_stable_is_accepted(self):
        self.assertEqual(notes.note("1.4", "stable")["channel"], "stable")

    def test_experimental_is_accepted(self):
        self.assertEqual(notes.note("1.4", "experimental")["channel"], "experimental")

    def test_a_made_up_channel_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", "nightly")


class EntryTests(unittest.TestCase):
    def test_a_feature_with_a_patch_reference_is_accepted(self):
        self.assertEqual(notes.note("1.4", features=[dict(FEATURE)])["counts"]["features"], 1)

    def test_a_feature_with_a_pull_request_reference_is_accepted(self):
        item = {"text": "حاجة", "ref": "PR #193"}
        self.assertEqual(notes.note("1.4", features=[item])["counts"]["features"], 1)

    def test_a_feature_without_a_reference_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=[{"text": "حاجة"}])

    def test_a_feature_with_a_made_up_reference_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=[{"text": "حاجة", "ref": "commit abc"}])

    def test_an_entry_without_text_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=[{"ref": "P1"}])

    def test_an_entry_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=["حاجة"])

    def test_a_section_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features="حاجة")

    def test_a_known_issue_without_a_reference_is_accepted(self):
        self.assertEqual(notes.note("1.4", known=[{"text": "حاجة لسه"}])["counts"]["known"], 1)

    def test_a_known_issue_can_carry_a_blocking_flag(self):
        entry = notes.note("1.4", known=[{"text": "حاجة", "blocking": True}])
        self.assertTrue(entry["sections"]["known"][0]["blocking"])

    def test_a_blocking_flag_that_is_not_true_or_false_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", known=[{"text": "حاجة", "blocking": "yes"}])


class DuplicateTests(unittest.TestCase):
    def test_the_same_line_twice_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=[dict(FEATURE)], fixes=[dict(FEATURE)])

    def test_the_same_line_twice_in_one_section_is_refused(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=[dict(FEATURE), dict(FEATURE)])

    def test_case_does_not_hide_a_duplicate(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", features=[{"text": "Thing", "ref": "P1"},
                                        {"text": "thing", "ref": "P2"}])

    def test_different_lines_are_accepted(self):
        entry = notes.note("1.4", features=[dict(FEATURE), dict(FIX)])
        self.assertEqual(entry["counts"]["features"], 2)


class StableTests(unittest.TestCase):
    def test_a_blocking_issue_keeps_the_note_out_of_stable(self):
        with self.assertRaises(ValueError):
            notes.note("1.4", "stable", known=[{"text": "مشكلة مانعة", "blocking": True}])

    def test_a_blocking_issue_is_allowed_in_beta(self):
        entry = notes.note("1.4", "beta", known=[{"text": "مشكلة مانعة", "blocking": True}])
        self.assertEqual(entry["channel"], "beta")

    def test_a_non_blocking_issue_is_allowed_in_stable(self):
        entry = notes.note("1.4", "stable", known=[dict(ISSUE)])
        self.assertEqual(entry["channel"], "stable")


class TextTests(unittest.TestCase):
    def entry(self):
        return notes.note("1.4", "beta", features=[dict(FEATURE)], fixes=[dict(FIX)],
                          known=[dict(ISSUE)])

    def test_the_text_starts_with_the_version(self):
        self.assertTrue(self.entry()["text"].startswith("# إصدار 1.4"))

    def test_the_text_names_the_channel(self):
        self.assertIn("beta", self.entry()["text"])

    def test_the_text_has_the_three_sections(self):
        text = self.entry()["text"]
        for title in ("الميزات", "الإصلاحات", "المشاكل المعروفة"):
            self.assertIn(title, text)

    def test_every_line_carries_its_reference(self):
        self.assertIn("(P318)", self.entry()["text"])

    def test_a_known_issue_without_a_reference_has_no_parentheses(self):
        text = notes.note("1.4", known=[{"text": "حاجة لسه"}])["text"]
        self.assertIn("- حاجة لسه", text)

    def test_an_empty_note_says_so(self):
        self.assertIn("مفيش تغييرات", notes.note("1.4")["text"])

    def test_an_empty_section_is_not_printed(self):
        self.assertNotIn("الإصلاحات", notes.note("1.4", features=[dict(FEATURE)])["text"])

    def test_markdown_refuses_something_that_is_not_a_note(self):
        with self.assertRaises(ValueError):
            notes.markdown({"version": "1.4"})


class ShapeTests(unittest.TestCase):
    def test_the_total_adds_the_three_sections(self):
        entry = notes.note("1.4", features=[dict(FEATURE)], fixes=[dict(FIX)],
                           known=[dict(ISSUE)])
        self.assertEqual(entry["total"], 3)

    def test_the_counts_match_the_sections(self):
        entry = notes.note("1.4", features=[dict(FEATURE)])
        self.assertEqual(entry["counts"], {"features": 1, "fixes": 0, "known": 0})

    def test_the_sections_keep_their_order(self):
        entry = notes.note("1.4", features=[dict(FEATURE)], fixes=[dict(FIX)])
        self.assertEqual([key for key, _ in notes.SECTIONS], ["features", "fixes", "known"])
        self.assertIn("features", entry["sections"])

    def test_describe_says_the_numbers(self):
        text = notes.describe(notes.note("1.4", features=[dict(FEATURE)]))
        self.assertIn("1.4", text)
        self.assertIn("ميزة", text)

    def test_describe_refuses_something_that_is_not_a_note(self):
        with self.assertRaises(ValueError):
            notes.describe({"version": "1.4"})

    def test_the_module_writes_nothing(self):
        source = (LIB / "release_notes.py").read_text(encoding="utf-8")
        for word in ("open(", "subprocess", "urllib", "requests"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
