"""No window may show English text while the interface is Arabic.

The check is done by building the real windows in Arabic and reading the text
the user would actually see, not by searching the source: a string can be
translated in the table and still never reach the screen.
"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QLabel, QLineEdit,
                                 QPushButton)
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import localization  # noqa: E402

app = QApplication.instance() or QApplication([])

ARABIC = re.compile(r"[\u0600-\u06FF]")
LATIN = re.compile(r"[A-Za-z]")

# Names and technical terms that stay in Latin script on purpose.
ALLOWED = {"Abo Rawya", "Abo Rawya OS", "Rawya", "Abshdy", "Dolphin", "Nemo", "Proton",
           "APK", "JSON", "SHA-256", "English", "Aurora", "Paper", "Arcade", "KDE",
           "Windows", "Linux", "Android", "APT", "Qt", "MiB", "GiB", "USB", "SSD", "ISO"}


def visible_text(window):
    out = []
    for cls in (QLabel, QPushButton, QCheckBox):
        out.extend(child.text() for child in window.findChildren(cls) if child.text())
    out.extend(child.placeholderText() for child in window.findChildren(QLineEdit)
               if child.placeholderText())
    language_menu = getattr(window, "language_choice", None)
    for combo in window.findChildren(QComboBox):
        if combo is language_menu:
            # A language menu names every language the way that language is named,
            # so its items are not "English left untranslated": translating them
            # would hide the language the owner is looking for.
            continue
        out.extend(combo.itemText(index) for index in range(combo.count()))
    if window.windowTitle():
        out.append(window.windowTitle())
    return out


def untranslated(window):
    missing = set()
    for text in visible_text(window):
        stripped = text.strip()
        if not stripped or ARABIC.search(stripped) or not LATIN.search(stripped):
            continue
        if stripped in ALLOWED:
            continue
        missing.add(stripped)
    return missing


class ArabicCoverageTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._dir.name
        self.addCleanup(self._restore)
        localization.save_language("ar")

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous

    def _windows(self):
        import android_manager, behavior_studio, developer_studio, hub, mascot_studio
        import playground, reader_window, runtime_window, settings, theme_editor, trash_window
        return [("hub", hub.Hub), ("settings", settings.Settings),
                ("theme_editor", theme_editor.ThemeEditor),
                ("trash_window", trash_window.TrashWindow),
                ("runtime_window", runtime_window.RuntimeWindow),
                ("mascot_studio", mascot_studio.MascotStudio),
                ("android_manager", android_manager.AndroidManager),
                ("behavior_studio", behavior_studio.BehaviorStudio),
                ("developer_studio", developer_studio.DeveloperStudio),
                ("reader_window", reader_window.ReaderWindow),
                ("playground", playground.Playground)]

    def test_no_window_shows_english_while_the_interface_is_arabic(self):
        for name, build in self._windows():
            with self.subTest(window=name):
                window = build()
                try:
                    localization.localize(window)
                    missing = untranslated(window)
                    self.assertEqual(missing, set(), f"{name} still shows English: {sorted(missing)}")
                finally:
                    window.close()

    def test_the_optional_dialogs_are_fully_translated_in_arabic(self):
        import defense_lab_ui, install_profiles_ui
        for name, build in (("installation_modes", install_profiles_ui.InstallationModes),
                            ("defensive_lab", defense_lab_ui.DefensiveLab)):
            with self.subTest(window=name):
                window = build()
                try:
                    localization.localize(window)
                    if getattr(window, "language", None) is not None:
                        index = window.language.findData("ar")
                        if index >= 0:
                            window.language.setCurrentIndex(index)
                            app.processEvents()
                    missing = untranslated(window)
                    self.assertEqual(missing, set(), f"{name} still shows English: {sorted(missing)}")
                finally:
                    window.close()

    def test_the_interface_language_decides_and_english_still_works(self):
        import behavior_studio
        localization.save_language("en")
        window = behavior_studio.BehaviorStudio()
        try:
            localization.localize(window)
            self.assertIn("Save rules", visible_text(window))
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()


class DialogLanguageTests(unittest.TestCase):
    """A dialog follows the interface until the user picks a language itself."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._dir.name
        self.addCleanup(self._restore)

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous

    def _dialogs(self):
        import defense_lab_ui, install_profiles_ui
        return [("installation_modes", install_profiles_ui.InstallationModes),
                ("defensive_lab", defense_lab_ui.DefensiveLab)]

    def test_an_arabic_interface_opens_the_dialogs_in_arabic(self):
        localization.save_language("ar")
        for name, build in self._dialogs():
            with self.subTest(window=name):
                window = build()
                try:
                    self.assertEqual(window.language.currentData(), "ar")
                    localization.localize(window)
                    self.assertEqual(untranslated(window), set())
                finally:
                    window.close()

    def test_an_english_interface_opens_them_in_english(self):
        localization.save_language("en")
        for name, build in self._dialogs():
            with self.subTest(window=name):
                window = build()
                try:
                    self.assertEqual(window.language.currentData(), "en")
                finally:
                    window.close()

    def test_an_explicit_choice_survives_a_change_of_interface_language(self):
        localization.save_language("ar")
        for name, build in self._dialogs():
            with self.subTest(window=name):
                window = build()
                try:
                    window.language.setCurrentIndex(window.language.findData("en"))
                    app.processEvents()
                finally:
                    window.close()
                from preferences import load
                self.assertTrue(load()["installation_modes_language_set"])
                self.assertEqual(load()["installation_modes_language"], "en")
                localization.save_language("ar")
                again = build()
                try:
                    self.assertEqual(again.language.currentData(), "en",
                                     "the user's own pick must win over the interface")
                finally:
                    again.close()
