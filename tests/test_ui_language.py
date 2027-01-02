"""The interface speaks one language at a time, and nothing is left in the other.

Every line the owner reads has to be Arabic when the interface is Arabic, and the
places that can go wrong are few: a key the Arabic side never got, a literal handed
to a bridge that has no Arabic for it, a screen that never asks for a translation at
all, or a `translate()` key nothing answers.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ui_language_audit  # noqa: E402

LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"


def folder(files):
    place = tempfile.TemporaryDirectory()
    for name, text in files.items():
        (Path(place.name) / name).write_text(text, encoding="utf-8")
    return place


class TheShippedInterfaceHasNoEnglishLeft(unittest.TestCase):
    def test_no_key_the_arabic_side_never_got(self):
        found = [item for item in ui_language_audit.scan(LIB)
                 if item["kind"] == "missing_translation"]
        self.assertEqual(found, [], ui_language_audit.describe(found))

    def test_no_literal_the_bridge_cannot_translate(self):
        found = [item for item in ui_language_audit.scan(LIB)
                 if item["kind"] == "untranslated_widget"]
        self.assertEqual(found, [], ui_language_audit.describe(found))

    def test_no_screen_built_in_one_language(self):
        found = [item for item in ui_language_audit.scan(LIB) if item["kind"] == "english_only"]
        self.assertEqual(found, [], ui_language_audit.describe(found))

    def test_no_translate_key_nothing_answers(self):
        found = [item for item in ui_language_audit.scan(LIB) if item["kind"] == "unknown_key"]
        self.assertEqual(found, [], ui_language_audit.describe(found))

    def test_no_arabic_sentence_carrying_an_untranslated_word(self):
        found = [item for item in ui_language_audit.scan(LIB)
                 if item["kind"] == "latin_in_arabic"]
        self.assertEqual(found, [], ui_language_audit.describe(found))

    def test_the_audit_really_reads_the_tree(self):
        self.assertGreater(len(list(LIB.glob("*.py"))), 60)
        self.assertGreater(len(ui_language_audit.table(LIB)), 200)


class ItFindsWhatHides(unittest.TestCase):
    def test_a_key_the_arabic_side_never_got(self):
        place = folder({"screen.py": 'WORDS = {"en": {"title": "Title", "save": "Save"},\n'
                                    '         "ar": {"title": "عنوان"}}\n'})
        self.addCleanup(place.cleanup)
        found = ui_language_audit.scan(place.name)
        missing = [item for item in found if item["kind"] == "missing_translation"]
        self.assertEqual(missing[0]["text"], "save")

    def test_a_literal_the_bridge_does_not_know(self):
        place = folder({"screen.py": 'from PyQt6.QtWidgets import QLabel\n'
                                    'label = QLabel(_t("Save rules now"))\n'
                                    'def _t(text):\n    return text\n'})
        self.addCleanup(place.cleanup)
        found = ui_language_audit.scan(place.name)
        self.assertEqual([item["kind"] for item in found], ["untranslated_widget"])

    def test_a_widget_built_from_an_english_sentence(self):
        place = folder({"screen.py": 'from PyQt6.QtWidgets import QLabel\n'
                                    'label = QLabel("Save rules and restart the mascot")\n'})
        self.addCleanup(place.cleanup)
        self.assertEqual([item["kind"] for item in ui_language_audit.scan(place.name)],
                         ["english_only"])

    def test_a_key_module_is_checked_by_its_keys_not_its_literals(self):
        place = folder({
            "localization.py": 'STRINGS = {"hub_subtitle": {"en": "Your personal workspace",\n'
                               '                                   "ar": "مساحة عملك"}}\n',
            "screen.py": 'from PyQt6.QtWidgets import QLabel\n'
                         'from localization import translate\n'
                         'label = QLabel("Your personal workspace")\n'
                         'label.setText(translate("hub_subtitle", "ar"))\n'})
        self.addCleanup(place.cleanup)
        self.assertEqual(ui_language_audit.scan(place.name), [])

    def test_names_and_placeholders_are_not_defects(self):
        place = folder({"screen.py": 'from PyQt6.QtWidgets import QLabel\n'
                                    'a = QLabel("BIOS")\n'
                                    'b = QLabel("{}")\n'
                                    'WORDS = {"en": {"p": "/dev/sda"},\n'
                                    '         "ar": {"p": "القرص /dev/sda على BIOS و%d"}}\n'})
        self.addCleanup(place.cleanup)
        self.assertEqual(ui_language_audit.scan(place.name), [])

    def test_a_file_that_does_not_parse_is_reported_not_skipped(self):
        place = folder({"broken.py": "def oops(:\n"})
        self.addCleanup(place.cleanup)
        self.assertEqual([item["kind"] for item in ui_language_audit.scan(place.name)],
                         ["unreadable"])

    def test_the_report_names_file_and_line(self):
        place = folder({"screen.py": 'WORDS = {"en": {"a": "A", "b": "B"},\n'
                                    '         "ar": {"a": "أ"}}\n'})
        self.addCleanup(place.cleanup)
        lines = ui_language_audit.describe(ui_language_audit.scan(place.name))
        self.assertTrue(lines[0].startswith("screen.py:"))


if __name__ == "__main__":
    unittest.main()


class TablesAreTranslatedToo(unittest.TestCase):
    def test_a_table_header_with_no_arabic_is_a_finding(self):
        place = folder({"screen.py": 'from PyQt6.QtWidgets import QTableWidget\n'
                                    'table = QTableWidget(0, 2)\n'
                                    'table.setHorizontalHeaderLabels(["Tool", "Package"])\n'})
        self.addCleanup(place.cleanup)
        found = ui_language_audit.scan(place.name)
        self.assertEqual([item["kind"] for item in found],
                         ["untranslated_table", "untranslated_table"])

    def test_a_translated_header_is_not_a_finding(self):
        place = folder({"localization.py": 'STRINGS = {}\n'
                                          'TABLE = {"Tool": "الأداة"}\n',
                        "screen.py": 'from PyQt6.QtWidgets import QTableWidget\n'
                                    'table = QTableWidget(0, 1)\n'
                                    'table.setHorizontalHeaderLabels(["الأداة"])\n'})
        self.addCleanup(place.cleanup)
        self.assertEqual(ui_language_audit.scan(place.name), [])


class LocalizeTurnsTheWindowToo(unittest.TestCase):
    def test_translating_a_window_sets_its_direction(self):
        try:
            from PyQt6.QtCore import Qt
            from PyQt6.QtWidgets import QApplication, QLabel
        except ImportError as exc:  # pragma: no cover
            raise unittest.SkipTest("PyQt6 is required for this module: {}".format(exc))
        from localization import localize
        app = QApplication.instance() or QApplication([])
        label = QLabel("Language")
        localize(label, "ar")
        self.assertEqual(label.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        localize(label, "en")
        self.assertEqual(label.layoutDirection(), Qt.LayoutDirection.LeftToRight)
