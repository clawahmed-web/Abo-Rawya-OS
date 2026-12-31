"""What a drop on the island means, before anything is opened."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import drop_consent
import island_drop as island

PATH = "/home/ahmed/notes.txt"


def item(kind=island.FILE, **extra):
    body = {"kind": kind}
    if kind == island.FILE:
        body["path"] = PATH
    if kind == island.TEXT:
        body["text"] = "اشتري خبز"
    if kind == island.LINK:
        body["url"] = "https://example.test/a"
    body.update(extra)
    return body


class TargetTests(unittest.TestCase):
    def test_the_island_has_three_targets(self):
        self.assertEqual(len(island.targets()), 3)

    def test_every_target_has_a_label(self):
        for target in island.targets():
            self.assertTrue(target["label"])

    def test_the_task_target_takes_text(self):
        self.assertTrue(island.takes(island.TASKS, island.TEXT))

    def test_the_task_target_does_not_take_a_file(self):
        self.assertFalse(island.takes(island.TASKS, island.FILE))

    def test_the_preview_target_takes_a_file(self):
        self.assertTrue(island.takes(island.PREVIEW, island.FILE))

    def test_the_open_target_takes_a_link(self):
        self.assertTrue(island.takes(island.OPEN, island.LINK))

    def test_an_unknown_target_is_refused(self):
        with self.assertRaises(ValueError):
            island.takes("recycle", island.FILE)

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            island.takes(island.TASKS, "photo")


class TextTests(unittest.TestCase):
    def test_text_on_the_task_target_becomes_a_draft(self):
        answer = island.receive(island.TASKS, item(island.TEXT))
        self.assertEqual(answer["action"], "draft_task")

    def test_a_draft_needs_no_file_consent(self):
        self.assertFalse(island.receive(island.TASKS, item(island.TEXT))["needs_approval"])

    def test_the_draft_says_no_file_was_read(self):
        self.assertIn("مفيش ملف", island.receive(island.TASKS, item(island.TEXT))["reason"])

    def test_empty_text_is_refused(self):
        self.assertFalse(island.receive(island.TASKS, item(island.TEXT, text="   "))["accepted"])

    def test_text_on_the_preview_target_is_refused(self):
        self.assertFalse(island.receive(island.PREVIEW, item(island.TEXT))["accepted"])


class FileTests(unittest.TestCase):
    def test_a_file_on_the_preview_target_is_accepted(self):
        self.assertTrue(island.receive(island.PREVIEW, item())["accepted"])

    def test_a_file_is_only_previewed(self):
        self.assertEqual(island.receive(island.PREVIEW, item())["action"], "preview")

    def test_a_preview_needs_no_approval(self):
        self.assertFalse(island.receive(island.PREVIEW, item())["needs_approval"])

    def test_the_reason_says_reading_needs_a_yes(self):
        self.assertIn("القراءة", island.receive(island.PREVIEW, item())["reason"])

    def test_a_file_on_the_task_target_is_refused(self):
        self.assertFalse(island.receive(island.TASKS, item())["accepted"])

    def test_the_refusal_names_the_target(self):
        self.assertIn("المهام", island.receive(island.TASKS, item())["reason"])

    def test_a_relative_path_is_refused(self):
        with self.assertRaises(ValueError):
            island.receive(island.PREVIEW, item(path="notes.txt"))

    def test_an_empty_path_is_refused(self):
        with self.assertRaises(ValueError):
            island.receive(island.PREVIEW, item(path=""))

    def test_an_over_long_path_is_refused(self):
        with self.assertRaises(ValueError):
            island.receive(island.PREVIEW, item(path="/" + "a" * 2000))

    def test_a_grant_for_reading_turns_the_drop_into_preview_and_read(self):
        grant = drop_consent.answer("read", PATH, True, at=10)
        answer = island.receive(island.PREVIEW, item(), grant=grant, now=20)
        self.assertEqual(answer["action"], "preview_and_read")

    def test_a_grant_for_another_file_does_not_count(self):
        grant = drop_consent.answer("read", "/home/ahmed/other.txt", True, at=10)
        answer = island.receive(island.PREVIEW, item(), grant=grant, now=20)
        self.assertEqual(answer["action"], "preview")

    def test_a_stale_grant_does_not_count(self):
        grant = drop_consent.answer("read", PATH, True, at=10)
        answer = island.receive(island.PREVIEW, item(), grant=grant, now=10 + drop_consent.GRANT_SECONDS + 1)
        self.assertEqual(answer["action"], "preview")

    def test_a_refused_grant_does_not_count(self):
        grant = drop_consent.answer("read", PATH, False, at=10)
        answer = island.receive(island.PREVIEW, item(), grant=grant, now=20)
        self.assertEqual(answer["action"], "preview")

    def test_the_path_is_carried_back(self):
        self.assertEqual(island.receive(island.PREVIEW, item())["path"], PATH)


class LinkTests(unittest.TestCase):
    def test_a_link_on_the_open_target_is_accepted(self):
        self.assertTrue(island.receive(island.OPEN, item(island.LINK))["accepted"])

    def test_opening_a_link_needs_a_confirmation(self):
        self.assertTrue(island.receive(island.OPEN, item(island.LINK))["needs_approval"])

    def test_a_link_without_a_scheme_is_refused(self):
        self.assertFalse(island.receive(island.OPEN, item(island.LINK, url="example.test"))["accepted"])

    def test_a_link_on_the_preview_target_is_refused(self):
        self.assertFalse(island.receive(island.PREVIEW, item(island.LINK))["accepted"])


class AnswerTests(unittest.TestCase):
    def test_an_unknown_target_is_refused(self):
        self.assertFalse(island.receive("recycle", item())["accepted"])

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            island.receive(island.PREVIEW, {"kind": "photo", "path": PATH})

    def test_a_non_dict_item_is_refused(self):
        with self.assertRaises(ValueError):
            island.receive(island.PREVIEW, PATH)

    def test_describe_returns_the_reason(self):
        self.assertTrue(island.describe(island.receive(island.PREVIEW, item())))

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            island.describe(None)

    def test_is_accepted_is_false_for_junk(self):
        self.assertFalse(island.is_accepted(None))
        self.assertFalse(island.is_accepted({}))


class SafetyTests(unittest.TestCase):
    def test_the_module_opens_nothing(self):
        source = (LIB / "island_drop.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "open(", "shutil", "Path("):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = island.receive(island.PREVIEW, item())
        second = island.receive(island.PREVIEW, item())
        self.assertEqual(first, second)

    def test_the_kinds_are_named(self):
        self.assertEqual(island.KINDS, ("text", "file", "link"))


if __name__ == "__main__":
    unittest.main()
