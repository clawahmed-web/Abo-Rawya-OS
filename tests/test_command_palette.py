import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from command_palette import (Entry, build, decide, from_hub_apps, normalize, search)

ENTRIES = build([
    Entry("settings", "الإعدادات", ("preferences", "ضبط")),
    Entry("backup", "النسخ الاحتياطي", ("backup",)),
    Entry("settings-history", "سجل الإعدادات", ()),
    Entry("disk", "تنسيق القرص", ("format",), "disk", True),
    Entry("hub", "مركز البرامج", ("hub", "apps"), "screen"),
])


class Normalize(unittest.TestCase):
    def test_alef_and_letter_forms_fold(self):
        self.assertEqual(normalize("الإعدادات"), normalize("الاعدادات"))
        self.assertEqual(normalize("مصطفى"), normalize("مصطفي"))

    def test_diacritics_and_extra_spaces_fold(self):
        self.assertEqual(normalize("  النَّسْخ   الاحتياطي "), normalize("النسخ الاحتياطي"))

    def test_rejects_non_text(self):
        with self.assertRaises(ValueError):
            normalize(5)


class Search(unittest.TestCase):
    def test_typed_alef_finds_the_written_one(self):
        self.assertEqual(search(ENTRIES, "الاعدادات")[0].id, "settings")

    def test_exact_label_comes_first(self):
        self.assertEqual(search(ENTRIES, "سجل الإعدادات")[0].id, "settings-history")

    def test_prefix_beats_contains(self):
        found = [e.id for e in search(ENTRIES, "النسخ")]
        self.assertEqual(found[0], "backup")

    def test_keyword_is_searchable(self):
        self.assertEqual(search(ENTRIES, "format")[0].id, "disk")

    def test_empty_query_keeps_order_and_limit(self):
        self.assertEqual([e.id for e in search(ENTRIES, "", limit=2)], ["settings", "backup"])

    def test_limit_is_respected(self):
        self.assertLessEqual(len(search(ENTRIES, "ا", limit=2)), 2)

    def test_nonsense_finds_nothing(self):
        self.assertEqual(search(ENTRIES, "zzz"), [])

    def test_bad_limit_is_refused(self):
        with self.assertRaises(ValueError):
            search(ENTRIES, "ا", limit=0)


class Decide(unittest.TestCase):
    def test_plain_screen_runs(self):
        self.assertEqual(decide(ENTRIES[0]), "run")

    def test_dangerous_entry_asks_first(self):
        disk = [e for e in ENTRIES if e.id == "disk"][0]
        self.assertEqual(decide(disk), "ask")
        self.assertEqual(decide(disk, confirmed=True), "run")

    def test_kind_alone_can_be_dangerous(self):
        self.assertEqual(decide(Entry("x", "حذف نسخة", (), "delete")), "ask")


class Index(unittest.TestCase):
    def test_duplicate_ids_are_refused(self):
        with self.assertRaises(ValueError):
            build([Entry("a", "أ"), Entry("a", "ب")])

    def test_blank_label_is_refused(self):
        with self.assertRaises(ValueError):
            Entry("a", "   ")

    def test_hub_apps_are_read_not_copied(self):
        entries = from_hub_apps({"Files": ("dolphin", ()), "Browser": ("firefox-esr", ())})
        self.assertEqual([e.id for e in entries], ["app:files", "app:browser"])
        self.assertEqual(search(entries, "browser")[0].label, "Browser")
