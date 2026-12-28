"""The engine's own memory: what stays here, what may leave, and a wipe that sticks."""
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import engine_memory as memory


class AddTests(unittest.TestCase):
    def test_an_item_comes_back_as_it_was_stored(self):
        store = memory.Memory()
        item = store.add("أحمد بيحب القهوة السادة", "preference")
        self.assertEqual(item["kind"], "preference")
        self.assertTrue(item["id"])

    def test_every_item_gets_its_own_id(self):
        store = memory.Memory()
        first = store.add("واحد")
        second = store.add("اتنين")
        self.assertNotEqual(first["id"], second["id"])

    def test_an_empty_item_is_refused(self):
        with self.assertRaises(ValueError):
            memory.Memory().add("   ")

    def test_an_item_longer_than_the_limit_is_refused(self):
        with self.assertRaises(ValueError):
            memory.Memory().add("ا" * (memory.MAX_TEXT + 1))

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            memory.Memory().add("حاجة", "rumour")

    def test_an_item_can_be_private(self):
        item = memory.Memory().add("رقم شخصي", private=True)
        self.assertTrue(item["private"])

    def test_a_memory_that_is_full_refuses_more(self):
        store = memory.Memory()
        store.items = [{"id": str(n), "text": "x", "kind": "fact", "private": False,
                        "source": "", "created": "2026-12-29T00:00:00Z"}
                       for n in range(memory.MAX_ITEMS)]
        with self.assertRaises(ValueError):
            store.add("حاجة زيادة")

    def test_the_same_id_twice_is_refused(self):
        store = memory.Memory()
        store.add("حاجة", item_id="abc123")
        with self.assertRaises(ValueError):
            store.add("حاجة تانية", item_id="abc123")


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.store = memory.Memory()
        self.store.add("أحمد بيحب القهوة السادة", "preference")
        self.store.add("المشروع اسمه أبو راوي أو إس", "fact")

    def test_one_word_finds_the_item(self):
        self.assertEqual(len(self.store.recall("القهوة")), 1)

    def test_two_words_both_have_to_be_there(self):
        self.assertEqual(self.store.recall("القهوة المشروع"), [])

    def test_an_unknown_word_finds_nothing(self):
        self.assertEqual(self.store.recall("شاي"), [])

    def test_the_newest_comes_first(self):
        self.store.add("القهوة باللبن كمان", "note")
        found = self.store.recall("القهوة")
        self.assertEqual(len(found), 2)
        self.assertGreaterEqual(found[0]["created"], found[1]["created"])

    def test_a_limit_is_respected(self):
        self.assertEqual(len(self.store.recall("القهوة", limit=1)), 1)

    def test_an_empty_search_is_refused(self):
        with self.assertRaises(ValueError):
            self.store.recall("  ")


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        self.store = memory.Memory()
        self.store.add("المشروع أبو راوي", "fact")
        self.store.add("رقم الهوية", "note", private=True)

    def test_only_what_is_not_private_may_leave(self):
        leaving = self.store.for_cloud()
        self.assertEqual(len(leaving), 1)
        self.assertNotIn("رقم الهوية", json.dumps(leaving, ensure_ascii=False))

    def test_the_report_separates_what_leaves_from_what_stays(self):
        report = self.store.report()
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["leaves"], 1)
        self.assertEqual(report["stays"], 1)

    def test_the_report_counts_each_kind(self):
        self.assertEqual(self.store.report()["per_kind"]["fact"], 1)


class WipeTests(unittest.TestCase):
    def setUp(self):
        self.store = memory.Memory()
        self.store.add("حاجة أولى", "fact")
        self.store.add("حاجة تانية", "note")
        self.store.add("حاجة خاصة", "note", private=True)

    def test_forgetting_one_item_leaves_the_rest(self):
        target = self.store.items[0]["id"]
        self.assertTrue(self.store.forget(target))
        self.assertEqual(len(self.store.items), 2)

    def test_forgetting_something_absent_says_so(self):
        self.assertFalse(self.store.forget("nope"))

    def test_wiping_a_kind_drops_only_that_kind(self):
        self.assertEqual(self.store.wipe_kind("note"), 2)
        self.assertEqual(len(self.store.items), 1)

    def test_wiping_everything_says_how_many_went(self):
        self.assertEqual(self.store.wipe_all(), 3)
        self.assertEqual(self.store.items, [])

    def test_nothing_comes_back_after_a_wipe(self):
        self.store.wipe_all()
        self.assertEqual(self.store.recall("حاجة"), [])
        self.assertEqual(self.store.for_cloud(), [])


class FileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "memory.json")

    def test_what_was_saved_is_read_back(self):
        store = memory.Memory()
        store.add("المشروع أبو راوي", "fact")
        store.save(self.path)
        again = memory.Memory.load(self.path)
        self.assertEqual(len(again.items), 1)
        self.assertEqual(again.items[0]["text"], "المشروع أبو راوي")

    def test_the_file_is_only_for_the_owner(self):
        store = memory.Memory()
        store.add("حاجة")
        store.save(self.path)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_a_missing_file_starts_empty(self):
        again = memory.Memory.load(os.path.join(self.folder, "nothing.json"))
        self.assertEqual(again.items, [])

    def test_a_broken_file_starts_empty_instead_of_crashing(self):
        Path(self.path).write_text("not json", encoding="utf-8")
        self.assertEqual(memory.Memory.load(self.path).items, [])

    def test_a_wipe_empties_the_file_too(self):
        store = memory.Memory()
        store.add("حاجة")
        store.save(self.path)
        store.wipe_file()
        self.assertEqual(os.path.getsize(self.path), 0)
        self.assertEqual(memory.Memory.load(self.path).items, [])

    def test_saving_needs_a_path(self):
        with self.assertRaises(ValueError):
            memory.Memory().save()


if __name__ == "__main__":
    unittest.main()
