"""A crash report is redacted before it is written, and shared only with a yes."""
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import crash_reports as crashes

HOME = "/home/ahmed"
TOKEN = "ghp_abcdefghijklmnopqrstuvwxyz123456"


class RedactTests(unittest.TestCase):
    def test_the_home_path_is_taken_out(self):
        cleaned, removed = crashes.redact("الملف في /home/ahmed/projects/app.py", HOME)
        self.assertNotIn("/home/ahmed", cleaned)
        self.assertGreater(removed, 0)

    def test_another_home_path_is_taken_out_too(self):
        cleaned, _ = crashes.redact("at /home/someone/thing.py:12", HOME)
        self.assertNotIn("/home/someone", cleaned)

    def test_a_token_is_taken_out(self):
        cleaned, _ = crashes.redact("token={}".format(TOKEN), HOME)
        self.assertNotIn(TOKEN, cleaned)

    def test_a_bearer_header_is_taken_out(self):
        cleaned, _ = crashes.redact("Authorization: Bearer abcdef123456", HOME)
        self.assertNotIn("abcdef123456", cleaned)

    def test_a_long_run_is_taken_out(self):
        cleaned, _ = crashes.redact("key {}".format("a" * 40), HOME)
        self.assertNotIn("a" * 40, cleaned)

    def test_plain_text_is_left_alone(self):
        cleaned, removed = crashes.redact("المحرك وقف فجأة", HOME)
        self.assertEqual(cleaned, "المحرك وقف فجأة")
        self.assertEqual(removed, 0)

    def test_what_was_removed_is_counted(self):
        _, removed = crashes.redact("{} و{}".format(TOKEN, "b" * 30), HOME)
        self.assertGreaterEqual(removed, 2)


class RecordTests(unittest.TestCase):
    def test_a_record_carries_what_happened(self):
        record = crashes.record("abo-rawya", "1.3", "المحرك وقف")
        self.assertEqual(record["app"], "abo-rawya")
        self.assertEqual(record["message"], "المحرك وقف")

    def test_a_record_never_carries_the_home_path(self):
        record = crashes.record("app", "1.0", "في {}".format(HOME), home=HOME)
        self.assertNotIn(HOME, json.dumps(record, ensure_ascii=False))

    def test_a_record_says_how_much_was_removed(self):
        record = crashes.record("app", "1.0", "key={}".format(TOKEN), home=HOME)
        self.assertGreater(record["removed"], 0)

    def test_the_stack_is_cut_to_the_first_lines(self):
        stack = "\n".join("سطر {}".format(n) for n in range(40))
        record = crashes.record("app", "1.0", "وقف", stack=stack)
        self.assertEqual(len(record["stack"]), crashes.STACK_LINES)

    def test_the_stack_is_redacted_too(self):
        record = crashes.record("app", "1.0", "وقف", stack="في {}".format(TOKEN), home=HOME)
        self.assertNotIn(TOKEN, json.dumps(record, ensure_ascii=False))

    def test_a_record_without_an_app_is_refused(self):
        with self.assertRaises(ValueError):
            crashes.record("", "1.0", "وقف")

    def test_a_record_without_a_version_is_refused(self):
        with self.assertRaises(ValueError):
            crashes.record("app", " ", "وقف")

    def test_a_new_record_is_not_shared(self):
        self.assertFalse(crashes.record("app", "1.0", "وقف")["shared"])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "crashes.json")
        self.store = crashes.Store(self.path, limit=2)

    def add(self, message="وقف"):
        return self.store.add(crashes.record("app", "1.0", message))

    def test_a_report_is_kept(self):
        self.assertEqual(self.add()["kept"], 1)

    def test_the_oldest_is_dropped_when_full(self):
        self.add("أول")
        self.add("تاني")
        answer = self.add("تالت")
        self.assertEqual(answer["dropped"], 1)
        self.assertNotIn("أول", [report["message"] for report in self.store.reports])

    def test_a_report_can_be_read_by_id(self):
        self.add()
        found = self.store.get(self.store.ids()[0])
        self.assertEqual(found["app"], "app")

    def test_an_unknown_id_is_an_error(self):
        with self.assertRaises(KeyError):
            self.store.get("nope")

    def test_removing_says_whether_it_was_there(self):
        self.add()
        self.assertTrue(self.store.remove(self.store.ids()[0]))
        self.assertFalse(self.store.remove("nope"))

    def test_clearing_says_how_many_went(self):
        self.add()
        self.add()
        self.assertEqual(self.store.clear(), 2)


class ShareTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.store = crashes.Store(os.path.join(self.folder, "crashes.json"))
        self.store.add(crashes.record("app", "1.0", "وقف", home=HOME))
        self.report_id = self.store.ids()[0]

    def test_sharing_without_a_yes_is_refused(self):
        answer = self.store.share(self.report_id)
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "no_consent")

    def test_the_refusal_says_nothing_is_sent(self):
        self.assertIn("مفيش حاجة بتتبعت", self.store.share(self.report_id)["message"])

    def test_with_a_yes_the_redacted_text_comes_back(self):
        answer = self.store.share(self.report_id, consent=True)
        self.assertTrue(answer["ok"])
        self.assertIn("وقف", answer["text"])

    def test_the_shared_text_carries_no_home_path(self):
        self.assertNotIn(HOME, self.store.share(self.report_id, consent=True)["text"])

    def test_sharing_marks_the_report(self):
        self.store.share(self.report_id, consent=True)
        self.assertTrue(self.store.get(self.report_id)["shared"])

    def test_the_panel_says_sharing_is_off(self):
        self.assertEqual(self.store.report()["sharing"], "off")


class FileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "crashes.json")

    def test_the_file_is_only_for_the_owner(self):
        store = crashes.Store(self.path)
        store.add(crashes.record("app", "1.0", "وقف"))
        store.save()
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_what_was_saved_is_read_back(self):
        store = crashes.Store(self.path)
        store.add(crashes.record("app", "1.0", "وقف"))
        store.save()
        again = crashes.Store.load(self.path)
        self.assertEqual(len(again.reports), 1)

    def test_the_file_on_disk_carries_no_home_path(self):
        store = crashes.Store(self.path)
        store.add(crashes.record("app", "1.0", "في {}".format(HOME), home=HOME))
        store.save()
        self.assertNotIn(HOME, Path(self.path).read_text(encoding="utf-8"))

    def test_a_missing_file_starts_empty(self):
        self.assertEqual(crashes.Store.load(os.path.join(self.folder, "n.json")).reports, [])

    def test_a_broken_file_starts_empty(self):
        Path(self.path).write_text("not json", encoding="utf-8")
        self.assertEqual(crashes.Store.load(self.path).reports, [])


if __name__ == "__main__":
    unittest.main()
