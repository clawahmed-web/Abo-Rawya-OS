import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"))

import localization
from localization import LANGUAGES, STRINGS, clock_text, is_rtl, normalize, save_language, load_language, translate


class FakeDateTime:
    def __init__(self, weekday, text):
        self._weekday = weekday
        self._text = text

    def date(self):
        return self

    def dayOfWeek(self):
        return self._weekday

    def toString(self, _format):
        return self._text


class StringTableTests(unittest.TestCase):
    def test_every_key_has_both_languages(self):
        for key, entry in STRINGS.items():
            with self.subTest(key=key):
                self.assertTrue(entry.get("en"))
                self.assertTrue(entry.get("ar"))

    def test_unknown_key_is_returned_unchanged(self):
        self.assertEqual(translate("no-such-key", "ar"), "no-such-key")

    def test_unsupported_language_falls_back_to_english(self):
        self.assertEqual(translate("files", "fr"), "Files")
        self.assertEqual(normalize("fr"), "en")
        self.assertEqual(normalize(None), "en")

    def test_rtl_is_arabic_only(self):
        self.assertTrue(is_rtl("ar"))
        self.assertFalse(is_rtl("en"))
        self.assertFalse(is_rtl("de"))

    def test_arabic_clock_uses_arabic_weekday(self):
        stamp = FakeDateTime(6, "10:24:00")
        self.assertEqual(clock_text(stamp, "ar"), "السبت  10:24:00")
        self.assertEqual(clock_text(stamp, "en"), "10:24:00")

    def test_languages_cover_english_and_arabic(self):
        self.assertEqual(set(LANGUAGES), {"en", "ar"})


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        self._dir = tempfile.TemporaryDirectory()
        os.environ["XDG_CONFIG_HOME"] = self._dir.name

    def tearDown(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous
        self._dir.cleanup()

    def test_default_is_english(self):
        self.assertEqual(load_language(), "en")

    def test_save_and_load_roundtrip(self):
        save_language("ar")
        self.assertEqual(load_language(), "ar")
        save_language("en")
        self.assertEqual(load_language(), "en")

    def test_unsupported_language_is_rejected_and_nothing_changes(self):
        save_language("ar")
        with self.assertRaises(ValueError):
            save_language("fr")
        with self.assertRaises(ValueError):
            save_language(None)
        self.assertEqual(load_language(), "ar")

    def test_corrupt_language_value_falls_back_to_english(self):
        from preferences import config_path
        path = config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"interface_language": "klingon"}', encoding="utf-8")
        self.assertEqual(load_language(), "en")


class BubbleArabicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PyQt6.QtWidgets import QApplication
        except ModuleNotFoundError as exc:
            # The pure-source review jobs have no Qt; the Qt gate installs it.
            raise unittest.SkipTest("PyQt6 is not installed here") from exc
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        self._dir = tempfile.TemporaryDirectory()
        os.environ["XDG_CONFIG_HOME"] = self._dir.name

    def tearDown(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous
        self._dir.cleanup()

    def test_bubble_speaks_arabic_and_flips_to_rtl(self):
        from PyQt6.QtCore import Qt
        from bubble import Bubble

        save_language("ar")
        bubble = Bubble(launcher=lambda *a: (True, 1), status_provider=lambda: {})
        self.assertEqual(bubble.shortcut_buttons["Mascot"].text(), "الشخصية")
        self.assertEqual(bubble.shortcut_buttons["Files"].text(), "الملفات")
        # The expand control is a chevron now; its Arabic label lives in the
        # accessible name and the tooltip, which is what a reader hears.
        self.assertEqual(bubble.expand.text(), "⋯")
        self.assertEqual(bubble.expand.accessibleName(), "المزيد")
        self.assertEqual(bubble.expand.toolTip(), "المزيد")
        self.assertEqual(bubble.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        # The clock names today's weekday, so the expectation is derived from
        # the same calendar instead of naming one day: a Saturday literal fails
        # every Sunday.
        from PyQt6.QtCore import QDate, QLocale
        weekday = QLocale(QLocale.Language.Arabic).dayName(QDate.currentDate().dayOfWeek())
        self.assertIn(weekday, bubble.clock.text())
        bubble.close()

    def test_toggle_language_switches_back_to_english(self):
        from PyQt6.QtCore import Qt
        from bubble import Bubble

        save_language("ar")
        bubble = Bubble(launcher=lambda *a: (True, 1), status_provider=lambda: {})
        self.assertTrue(bubble.toggle_language())
        self.assertEqual(bubble.shortcut_buttons["Mascot"].text(), "Mascot")
        self.assertEqual(bubble.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        self.assertEqual(load_language(), "en")
        bubble.close()

    def test_arabic_font_is_chosen_only_when_it_can_draw_arabic(self):
        from PyQt6.QtGui import QFontDatabase
        import localization as loc

        families = set(QFontDatabase.families())
        font = loc.interface_font("ar")
        if any(name in families for name in loc.ARABIC_FONT_FAMILIES):
            self.assertIsNotNone(font)
            self.assertIn(font.family(), loc.ARABIC_FONT_FAMILIES)
        else:
            self.assertIsNone(font)
        self.assertIsNone(loc.interface_font("en"))

    def test_bubble_and_hub_carry_the_arabic_font(self):
        from bubble import Bubble
        from hub import Hub
        import localization as loc

        save_language("ar")
        bubble = Bubble(launcher=lambda *a: (True, 1), status_provider=lambda: {})
        expected = loc.interface_font("ar")
        if expected is not None:
            self.assertEqual(bubble.font().family(), expected.family())
        bubble.close()
        hub = Hub(launcher=lambda *a: (True, 1))
        if expected is not None:
            self.assertEqual(hub.font().family(), expected.family())
        hub.close()

    def test_hub_speaks_arabic_and_flips_to_rtl(self):
        from PyQt6.QtCore import Qt
        from hub import Hub

        save_language("ar")
        hub = Hub(launcher=lambda *a: (True, 1))
        self.assertEqual(hub.buttons["Windows Bridge"].text(), "جسر ويندوز")
        self.assertEqual(hub.search.placeholderText(), "دوّر على برنامج…")
        self.assertEqual(hub.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        hub.search.setText("mascot")
        self.assertIn("مطابق", hub.status.text())
        self.assertTrue(hub.toggle_language())
        self.assertEqual(hub.buttons["Windows Bridge"].text(), "Windows Bridge")
        self.assertEqual(hub.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        hub.close()

    def test_hub_favorites_keep_english_keys_when_arabic(self):
        from hub import Hub

        save_language("ar")
        hub = Hub(launcher=lambda *a: (True, 1))
        hub.set_favorites(["Files", "Browser"], persist=False)
        self.assertEqual(set(hub.dock_buttons), {"Files", "Browser"})
        self.assertEqual(hub.dock_buttons["Files"].text(), "الملفات")
        hub.close()

    def test_status_label_uses_arabic_digits(self):
        from system_status import Status, label

        save_language("ar")
        text = label(Status(14, 0, None, None), "ar")
        self.assertIn("١٤٪", text)
        self.assertIn("٠س ٠د", text)
        self.assertNotIn("14", text)

    def test_file_manager_chooser_is_arabic(self):
        from PyQt6.QtCore import Qt
        from file_manager_setup import FileManagerSetup

        save_language("ar")
        dialog = FileManagerSetup(checker=lambda name: True)
        self.assertEqual(dialog.windowTitle(), "اختار مدير الملفات")
        self.assertEqual(dialog.apply_button.text(), "استخدم المدير المختار")
        self.assertEqual(dialog.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        dialog.close()

    def test_file_manager_chooser_marks_missing_manager_in_arabic(self):
        from file_manager_setup import FileManagerSetup

        save_language("ar")
        dialog = FileManagerSetup(checker=lambda name: False)
        self.assertIn("مش مثبَّت", dialog.choices["dolphin"].text())
        self.assertFalse(dialog.choices["dolphin"].isEnabled())
        dialog.close()

    def test_settings_row_persists_the_language(self):
        from settings import Settings

        save_language("en")
        window = Settings()
        index = window.language_choice.findData("ar-SA")
        self.assertGreaterEqual(index, 0)
        window.language_choice.setCurrentIndex(index)
        window.apply()
        # The menu carries every display language, so the choice is stored as its
        # tag; the catalogue reads it back as Arabic.
        self.assertEqual(load_language(), "ar")
        self.assertEqual(window.windowTitle(), "استوديو التصميم — الإعدادات")
        window.close()


if __name__ == "__main__":
    unittest.main()
