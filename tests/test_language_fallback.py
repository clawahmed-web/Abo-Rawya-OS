"""Any display language is a valid choice; only English and Arabic have words."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import language_choice
import localization
import preferences

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import rtl_apply
from PyQt6.QtCore import Qt

app = QApplication.instance() or QApplication([])


class TheCatalogue(unittest.TestCase):
    def test_arabic_reads_as_arabic(self):
        self.assertEqual(localization.normalize("ar"), "ar")

    def test_english_reads_as_english(self):
        self.assertEqual(localization.normalize("en"), "en")

    def test_a_language_the_catalogue_does_not_carry_reads_english(self):
        for tag in ("de-DE", "ja-JP", "fr-FR", "zh-CN"):
            self.assertEqual(localization.normalize(tag), "en", tag)

    def test_junk_reads_english_instead_of_failing(self):
        for bad in ("xx-YY", "", None, 7):
            self.assertEqual(localization.normalize(bad), "en")

    def test_a_word_missing_in_a_language_falls_back_to_english(self):
        key = next(iter(localization.STRINGS))
        self.assertEqual(localization.translate(key, "de-DE"),
                         localization.translate(key, "en"))

    def test_the_menu_lists_every_display_language(self):
        offers = language_choice.offers()
        self.assertEqual(len(offers), len(language_choice.WINDOWS))
        self.assertEqual(len({offer["code"] for offer in offers}), len(offers))
        for offer in offers:
            self.assertTrue(offer["name"])


class DirectionIsNotOwnedHere(unittest.TestCase):
    def test_the_catalogue_answers_in_its_own_two_languages(self):
        self.assertTrue(localization.is_rtl("ar"))
        self.assertFalse(localization.is_rtl("en"))
        self.assertFalse(localization.is_rtl("not-a-language"))

    def test_the_widget_walker_asks_it_too(self):
        self.assertEqual(rtl_apply.direction_for("ar-SA"), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(rtl_apply.direction_for("he-IL"), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(rtl_apply.direction_for("de-DE"), Qt.LayoutDirection.LeftToRight)

    def test_an_unknown_language_still_runs_left_to_right(self):
        self.assertEqual(rtl_apply.direction_for("xx"), Qt.LayoutDirection.LeftToRight)

    def test_a_non_string_is_refused(self):
        with self.assertRaises(ValueError):
            rtl_apply.direction_for(None)


class Saving(unittest.TestCase):
    def test_a_choice_the_menu_offers_survives_being_saved(self):
        # This is the defect the patch fixes: the store dropped anything but en/ar,
        # so a language the menu offered could not be kept.
        self.assertEqual(preferences.validate({"interface_language": "ar-SA"})["interface_language"],
                         "ar")
        self.assertEqual(preferences.validate({"interface_language": "de-DE"})["interface_language"],
                         "de")

    def test_a_language_nobody_carries_falls_back_to_the_default(self):
        kept = preferences.validate({"interface_language": "klingon"})["interface_language"]
        self.assertEqual(localization.normalize(kept), "en")

    def test_a_region_resolves_to_its_language_when_saved(self):
        self.assertEqual(preferences.validate({"interface_language": "ar-EG"})["interface_language"],
                         "ar")


if __name__ == "__main__":
    unittest.main()
