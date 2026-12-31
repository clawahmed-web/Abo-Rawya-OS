"""A file dropped on the mascot: looked at, then asked about, never lost."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import drop_consent
import mascot_drop as mascot

PATH = "/home/ahmed/notes.txt"


def item(**extra):
    body = {"kind": mascot.FILE, "path": PATH}
    body.update(extra)
    return body


class PreviewTests(unittest.TestCase):
    def test_a_file_is_accepted(self):
        self.assertTrue(mascot.receive(item())["accepted"])

    def test_a_file_is_only_previewed(self):
        self.assertEqual(mascot.receive(item())["action"], mascot.PREVIEW)

    def test_a_preview_needs_no_approval(self):
        self.assertFalse(mascot.receive(item())["needs_approval"])

    def test_the_preview_says_nothing_was_read(self):
        self.assertIn("مفيش حاجة اتقريت", mascot.receive(item())["reason"])

    def test_the_mascot_looks_at_the_file(self):
        self.assertEqual(mascot.receive(item())["mood"], mascot.MOOD_PREVIEW)

    def test_the_path_is_carried_back(self):
        self.assertEqual(mascot.receive(item())["path"], PATH)

    def test_a_relative_path_is_refused(self):
        with self.assertRaises(ValueError):
            mascot.receive(item(path="notes.txt"))

    def test_an_empty_path_is_refused(self):
        with self.assertRaises(ValueError):
            mascot.receive(item(path="  "))

    def test_an_over_long_path_is_refused(self):
        with self.assertRaises(ValueError):
            mascot.receive(item(path="/" + "a" * 2000))


class KindTests(unittest.TestCase):
    def test_text_is_refused(self):
        self.assertFalse(mascot.receive({"kind": mascot.TEXT, "text": "سلام"})["accepted"])

    def test_a_link_is_refused(self):
        self.assertFalse(mascot.receive({"kind": mascot.LINK, "url": "https://x.test"})["accepted"])

    def test_the_refusal_says_files_only(self):
        self.assertIn("ملفات بس", mascot.receive({"kind": mascot.TEXT})["reason"])

    def test_a_refused_drop_leaves_the_mascot_waiting(self):
        self.assertEqual(mascot.receive({"kind": mascot.TEXT})["mood"], mascot.MOOD_REFUSED)

    def test_a_non_dict_item_is_refused(self):
        with self.assertRaises(ValueError):
            mascot.receive(PATH)


class ReadTests(unittest.TestCase):
    def test_a_yes_for_this_file_allows_reading(self):
        grant = drop_consent.answer("read", PATH, True, at=10)
        self.assertEqual(mascot.receive(item(), grant=grant, now=20)["action"], "preview_and_read")

    def test_reading_shows_the_reading_mood(self):
        grant = drop_consent.answer("read", PATH, True, at=10)
        self.assertEqual(mascot.receive(item(), grant=grant, now=20)["mood"], mascot.MOOD_READ)

    def test_a_yes_for_another_file_does_not_count(self):
        grant = drop_consent.answer("read", "/home/ahmed/other.txt", True, at=10)
        self.assertEqual(mascot.receive(item(), grant=grant, now=20)["action"], mascot.PREVIEW)

    def test_an_old_yes_does_not_count(self):
        grant = drop_consent.answer("read", PATH, True, at=10)
        late = 10 + drop_consent.GRANT_SECONDS + 1
        self.assertEqual(mascot.receive(item(), grant=grant, now=late)["action"], mascot.PREVIEW)

    def test_a_no_does_not_count_as_a_yes(self):
        grant = drop_consent.answer("read", PATH, False, at=10)
        self.assertEqual(mascot.receive(item(), grant=grant, now=20)["action"], mascot.PREVIEW)


class DeleteTests(unittest.TestCase):
    def test_the_ask_says_it_needs_approval(self):
        self.assertTrue(mascot.request_delete(PATH)["needs_approval"])

    def test_the_ask_promises_a_recoverable_window(self):
        self.assertGreater(mascot.request_delete(PATH)["recoverable_days"], 0)

    def test_the_ask_names_the_window(self):
        self.assertIn(str(drop_consent.TRASH_DAYS), mascot.request_delete(PATH)["reason"])

    def test_a_delete_without_a_yes_does_not_happen(self):
        self.assertFalse(mascot.confirm_delete(PATH)["deleted"])

    def test_a_delete_without_a_yes_says_why(self):
        self.assertIn("موافقتك", mascot.confirm_delete(PATH)["reason"])

    def test_a_yes_for_this_file_deletes_to_the_bin(self):
        grant = drop_consent.answer("delete", PATH, True, at=10)
        answer = mascot.confirm_delete(PATH, grant=grant, now=20)
        self.assertTrue(answer["deleted"])

    def test_a_delete_is_always_to_the_bin(self):
        grant = drop_consent.answer("delete", PATH, True, at=10)
        self.assertTrue(mascot.confirm_delete(PATH, grant=grant, now=20)["to_bin"])

    def test_a_delete_is_recoverable(self):
        grant = drop_consent.answer("delete", PATH, True, at=10)
        self.assertTrue(mascot.is_recoverable(mascot.confirm_delete(PATH, grant=grant, now=20)))

    def test_a_yes_for_another_file_does_not_delete(self):
        grant = drop_consent.answer("delete", "/home/ahmed/other.txt", True, at=10)
        self.assertFalse(mascot.confirm_delete(PATH, grant=grant, now=20)["deleted"])

    def test_a_read_yes_does_not_cover_a_delete(self):
        grant = drop_consent.answer("read", PATH, True, at=10)
        self.assertFalse(mascot.confirm_delete(PATH, grant=grant, now=20)["deleted"])

    def test_an_old_delete_yes_does_not_count(self):
        grant = drop_consent.answer("delete", PATH, True, at=10)
        late = 10 + drop_consent.GRANT_SECONDS + 1
        self.assertFalse(mascot.confirm_delete(PATH, grant=grant, now=late)["deleted"])

    def test_a_delete_shows_the_bin_mood(self):
        grant = drop_consent.answer("delete", PATH, True, at=10)
        self.assertEqual(mascot.confirm_delete(PATH, grant=grant, now=20)["mood"], mascot.MOOD_DELETE)

    def test_request_delete_refuses_a_bad_path(self):
        with self.assertRaises(ValueError):
            mascot.request_delete("notes.txt")


class AnswerTests(unittest.TestCase):
    def test_describe_returns_the_reason(self):
        self.assertTrue(mascot.describe(mascot.receive(item())))

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            mascot.describe(None)

    def test_is_accepted_is_false_for_junk(self):
        self.assertFalse(mascot.is_accepted(None))

    def test_is_recoverable_is_false_for_junk(self):
        self.assertFalse(mascot.is_recoverable(None))
        self.assertFalse(mascot.is_recoverable({}))


class SafetyTests(unittest.TestCase):
    def test_the_module_touches_nothing(self):
        source = (LIB / "mascot_drop.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "open(", "shutil", "unlink", "Path("):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = mascot.receive(item())
        second = mascot.receive(item())
        self.assertEqual(first, second)

    def test_the_kinds_are_named(self):
        self.assertEqual((mascot.FILE, mascot.TEXT, mascot.LINK), ("file", "text", "link"))


if __name__ == "__main__":
    unittest.main()
