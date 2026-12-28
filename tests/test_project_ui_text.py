"""Every word of the project screen in both languages, with a way back when one is missing."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import project_ui_text as ui


class CatalogueTests(unittest.TestCase):
    def test_every_word_has_both_languages(self):
        self.assertEqual(ui.missing(), [])

    def test_there_are_words_to_show(self):
        self.assertGreater(ui.count(), 20)

    def test_a_whole_language_can_be_handed_over(self):
        arabic = ui.catalogue("ar")
        self.assertEqual(len(arabic), ui.count())
        self.assertTrue(all(word for word in arabic.values()))

    def test_the_english_catalogue_is_english(self):
        self.assertEqual(ui.catalogue("en")["projects.title"], "Projects")

    def test_a_language_that_is_not_one_of_the_two_is_refused(self):
        with self.assertRaises(ValueError):
            ui.catalogue("fr")

    def test_a_missing_word_is_reported(self):
        broken = dict(ui.STRINGS)
        broken["projects.title"] = ("المشاريع", "  ")
        self.assertEqual(ui.missing(broken), ["projects.title"])

    def test_a_pair_that_is_not_a_pair_is_reported(self):
        broken = dict(ui.STRINGS)
        broken["projects.new"] = ("جديد",)
        self.assertIn("projects.new", ui.missing(broken))

    def test_a_catalogue_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            ui.missing(["projects.title"])


class TextTests(unittest.TestCase):
    def test_a_word_comes_back_in_arabic(self):
        self.assertEqual(ui.text("projects.title", "ar"), "المشاريع")

    def test_a_word_comes_back_in_english(self):
        self.assertEqual(ui.text("projects.title", "en"), "Projects")

    def test_a_country_tag_is_read(self):
        self.assertEqual(ui.text("projects.title", "AR"), "المشاريع")

    def test_a_key_nobody_wrote_is_refused(self):
        with self.assertRaises(ValueError):
            ui.text("projects.teleport", "ar")

    def test_an_empty_key_is_refused(self):
        with self.assertRaises(ValueError):
            ui.text("   ", "ar")

    def test_a_language_that_is_not_one_of_the_two_is_refused(self):
        with self.assertRaises(ValueError):
            ui.text("projects.title", "fr")

    def test_a_word_missing_in_arabic_falls_back_to_english(self):
        broken = dict(ui.STRINGS)
        broken["projects.title"] = ("", "Projects")
        self.assertEqual(ui.text("projects.title", "ar", broken), "Projects")

    def test_a_word_missing_in_english_falls_back_to_arabic(self):
        broken = dict(ui.STRINGS)
        broken["projects.title"] = ("المشاريع", "")
        self.assertEqual(ui.text("projects.title", "en", broken), "المشاريع")

    def test_a_pair_that_is_not_a_pair_is_refused(self):
        broken = dict(ui.STRINGS)
        broken["projects.title"] = ("المشاريع",)
        with self.assertRaises(ValueError):
            ui.text("projects.title", "ar", broken)


class PlaceholderTests(unittest.TestCase):
    def test_a_count_is_filled_in_arabic(self):
        self.assertEqual(ui.text("projects.count", "ar", count=3), "3 مشروع")

    def test_a_count_is_filled_in_english(self):
        self.assertEqual(ui.text("projects.count", "en", count=3), "3 projects")

    def test_a_value_that_was_not_given_is_refused(self):
        with self.assertRaises(ValueError):
            ui.text("projects.count", "ar")

    def test_a_word_without_placeholders_takes_no_values(self):
        self.assertEqual(ui.text("projects.title", "en", extra="x"), "Projects")


class ScreenWordsTests(unittest.TestCase):
    def test_the_project_words_are_there(self):
        for key in ("projects.title", "projects.new", "projects.open", "projects.delete"):
            self.assertTrue(ui.text(key, "ar"))

    def test_the_template_and_theme_words_are_there(self):
        for key in ("template.pick", "theme.export", "theme.import", "theme.rollback"):
            self.assertTrue(ui.text(key, "en"))

    def test_the_widget_words_are_there(self):
        for key in ("widgets.add", "widgets.remove"):
            self.assertTrue(ui.text(key, "ar"))

    def test_the_settings_words_are_there(self):
        for key in ("settings.language", "settings.scale"):
            self.assertTrue(ui.text(key, "en"))

    def test_arabic_and_english_differ_for_every_word(self):
        for key in ui.KEYS:
            self.assertNotEqual(ui.word(key, "ar"), ui.word(key, "en"))

    def test_a_word_can_be_read_before_a_value_is_filled(self):
        self.assertIn("{count}", ui.word("projects.count", "en"))


if __name__ == "__main__":
    unittest.main()
