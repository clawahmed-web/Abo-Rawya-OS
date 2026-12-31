"""Preview is metadata only, a read needs this file's yes, and a bin is only promised when it can take it."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import drop_consent  # noqa: E402
import preview_confirm  # noqa: E402

FILE = "/home/owner/Documents/notes.txt"


def facts(**changes):
    base = {"path": FILE, "kind": "file", "size": 120, "changed": "2026-12-30",
            "device": 2049, "trash_device": 2049, "inside_trash": False}
    base.update(changes)
    return base


class PreviewTests(unittest.TestCase):
    def test_a_preview_shows_the_metadata_and_never_the_contents(self):
        answer = preview_confirm.preview(facts())
        self.assertTrue(answer["shown"])
        self.assertEqual(answer["fields"]["name"], "notes.txt")
        self.assertEqual(answer["fields"]["size"], 120)
        self.assertEqual(set(answer["fields"]), {"name", "path", "size", "changed"})
        for leaked in ("content", "body", "bytes", "text", "data"):
            self.assertNotIn(leaked, answer)
            self.assertNotIn(leaked, answer["fields"])

    def test_a_preview_never_asks_for_approval_because_it_reads_nothing(self):
        self.assertFalse(preview_confirm.preview(facts())["needs_approval"])

    def test_a_directory_is_not_previewed(self):
        answer = preview_confirm.preview(facts(kind="directory"))
        self.assertFalse(answer["shown"])
        self.assertIn("notes.txt", answer["reason"])

    def test_a_symlink_is_not_previewed(self):
        self.assertFalse(preview_confirm.preview(facts(kind="symlink"))["shown"])

    def test_a_device_is_not_previewed(self):
        self.assertFalse(preview_confirm.preview(facts(kind="device"))["shown"])

    def test_a_missing_file_says_it_is_missing(self):
        answer = preview_confirm.preview(facts(kind="missing"))
        self.assertFalse(answer["shown"])
        self.assertIn("مش موجود", answer["reason"])

    def test_a_relative_path_is_refused(self):
        with self.assertRaises(ValueError):
            preview_confirm.preview({"path": "notes.txt", "kind": "file"})

    def test_a_path_longer_than_the_limit_is_refused(self):
        with self.assertRaises(ValueError):
            preview_confirm.preview({"path": "/" + "a" * drop_consent.MAX_PATH, "kind": "file"})

    def test_facts_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            preview_confirm.preview("notes.txt")

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            preview_confirm.preview(facts(kind="folder"))

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            preview_confirm.preview(facts(size=-1))

    def test_a_bool_size_is_not_a_size(self):
        with self.assertRaises(ValueError):
            preview_confirm.preview(facts(size=True))


class ReadTests(unittest.TestCase):
    def test_a_read_without_a_yes_is_refused(self):
        answer = preview_confirm.read(facts())
        self.assertFalse(answer["allowed"])
        self.assertTrue(answer["needs_approval"])

    def test_a_yes_for_this_file_allows_the_read(self):
        grant = drop_consent.answer("read", FILE, True, 100)
        self.assertTrue(preview_confirm.read(facts(), grant, 100)["allowed"])

    def test_a_yes_for_another_file_does_not_count(self):
        grant = drop_consent.answer("read", "/home/owner/other.txt", True, 100)
        self.assertFalse(preview_confirm.read(facts(), grant, 100)["allowed"])

    def test_an_old_yes_does_not_count(self):
        grant = drop_consent.answer("read", FILE, True, 100)
        late = 100 + drop_consent.GRANT_SECONDS + 1
        self.assertFalse(preview_confirm.read(facts(), grant, late)["allowed"])

    def test_a_yes_to_delete_is_not_a_yes_to_read(self):
        grant = drop_consent.answer("delete", FILE, True, 100)
        self.assertFalse(preview_confirm.read(facts(), grant, 100)["allowed"])

    def test_a_saying_no_is_kept_as_no(self):
        grant = drop_consent.answer("read", FILE, False, 100)
        self.assertFalse(preview_confirm.read(facts(), grant, 100)["allowed"])

    def test_a_missing_file_is_named_missing_rather_than_not_a_file(self):
        answer = preview_confirm.read(facts(kind="missing"))
        self.assertFalse(answer["allowed"])
        self.assertIn("مش موجود", answer["reason"])

    def test_a_directory_is_not_read(self):
        answer = preview_confirm.read(facts(kind="directory"))
        self.assertFalse(answer["allowed"])
        self.assertIn("notes.txt", answer["reason"])


class DeleteTests(unittest.TestCase):
    def test_the_confirmation_names_the_window(self):
        ask = preview_confirm.request_delete(facts())
        self.assertTrue(ask["recoverable"])
        self.assertEqual(ask["recoverable_days"], drop_consent.TRASH_DAYS)
        self.assertIn(str(drop_consent.TRASH_DAYS), ask["reason"])

    def test_a_missing_file_is_named_missing_rather_than_not_a_file(self):
        ask = preview_confirm.request_delete(facts(kind="missing"))
        self.assertFalse(ask["recoverable"])
        self.assertIn("مش موجود", ask["reason"])

    def test_a_file_already_in_the_bin_is_not_offered_again(self):
        ask = preview_confirm.request_delete(facts(inside_trash=True))
        self.assertFalse(ask["recoverable"])
        self.assertEqual(ask["recoverable_days"], 0)

    def test_a_file_on_another_disk_is_not_promised_a_return(self):
        ask = preview_confirm.request_delete(facts(device=2050))
        self.assertFalse(ask["recoverable"])
        self.assertIn("قرص تاني", ask["reason"])

    def test_a_directory_is_not_promised_a_return(self):
        ask = preview_confirm.request_delete(facts(kind="directory"))
        self.assertFalse(ask["recoverable"])
        self.assertIn("مش ملف عادي", ask["reason"])

    def test_an_unknown_device_does_not_block_the_bin(self):
        ask = preview_confirm.request_delete(facts(device=None, trash_device=None))
        self.assertTrue(ask["recoverable"])

    def test_a_delete_without_a_yes_does_nothing(self):
        answer = preview_confirm.confirm_delete(facts())
        self.assertFalse(answer["deleted"])
        self.assertFalse(preview_confirm.is_recoverable(answer))

    def test_a_delete_with_a_yes_goes_to_the_bin(self):
        grant = drop_consent.answer("delete", FILE, True, 100)
        answer = preview_confirm.confirm_delete(facts(), grant, 100)
        self.assertTrue(answer["deleted"])
        self.assertTrue(preview_confirm.is_recoverable(answer))
        self.assertIn(str(drop_consent.TRASH_DAYS), answer["reason"])

    def test_a_yes_for_another_file_does_not_delete_this_one(self):
        grant = drop_consent.answer("delete", "/home/owner/other.txt", True, 100)
        self.assertFalse(preview_confirm.confirm_delete(facts(), grant, 100)["deleted"])

    def test_an_old_yes_does_not_delete(self):
        grant = drop_consent.answer("delete", FILE, True, 100)
        late = 100 + drop_consent.GRANT_SECONDS + 1
        self.assertFalse(preview_confirm.confirm_delete(facts(), grant, late)["deleted"])

    def test_an_unsafe_file_is_never_deleted_even_with_a_yes(self):
        grant = drop_consent.answer("delete", FILE, True, 100)
        answer = preview_confirm.confirm_delete(facts(device=2050), grant, 100)
        self.assertFalse(answer["deleted"])
        self.assertFalse(answer["to_bin"])

    def test_a_refused_delete_does_not_claim_a_bin(self):
        answer = preview_confirm.confirm_delete(facts(inside_trash=True))
        self.assertFalse(answer["to_bin"])
        self.assertEqual(answer["recoverable_days"], 0)


class DescribeTests(unittest.TestCase):
    def test_a_preview_line_is_the_reason(self):
        answer = preview_confirm.preview(facts())
        self.assertEqual(preview_confirm.describe(answer), answer["reason"])

    def test_describe_refuses_something_that_is_not_an_answer(self):
        with self.assertRaises(ValueError):
            preview_confirm.describe({"shown": True})

    def test_a_read_answer_is_not_a_recoverable_delete(self):
        self.assertFalse(preview_confirm.is_recoverable({"deleted": True, "to_bin": True,
                                                        "recoverable_days": 0}))

    def test_is_recoverable_needs_a_mapping(self):
        self.assertFalse(preview_confirm.is_recoverable("deleted"))


if __name__ == "__main__":
    unittest.main()
