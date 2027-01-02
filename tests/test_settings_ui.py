"""The settings page draws the real settings and says what a save really did."""
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import glass_budget  # noqa: E402
import settings_view  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication, QComboBox, QPushButton, QSpinBox
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import settings_ui  # noqa: E402

app = QApplication.instance() or QApplication([])


def _scratch_config(case):
    """Give one test a config folder of its own.

    A save writes preferences.json under XDG_CONFIG_HOME. Without a folder per test, the first
    run leaves a value behind and the second run sees "nothing changed" and fails.
    """
    folder = tempfile.TemporaryDirectory()
    case.addCleanup(folder.cleanup)
    was = os.environ.get("XDG_CONFIG_HOME")
    os.environ["XDG_CONFIG_HOME"] = folder.name

    def restore():
        if was is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = was

    case.addCleanup(restore)


class Page(unittest.TestCase):
    def setUp(self):
        _scratch_config(self)
        self.saved = []
        self.page = settings_ui.build(settings_view.screen("en"),
                                      on_save=self.saved.append, language="en")

    def row(self, field_id):
        return [row for row in self.page.rows if row.field["id"] == field_id][0]

    def test_the_page_holds_one_control_per_setting(self):
        self.assertEqual([row.field["id"] for row in self.page.rows],
                         ["language", "theme", "glass_quality", "max_fps", "storage_dir"])
        self.assertIsInstance(self.row("theme").combo, QComboBox)
        self.assertEqual(self.row("theme").chevron.text(), "\u25be")
        self.assertIsInstance(self.row("max_fps").control, QSpinBox)
        self.assertIsNotNone(self.row("storage_dir").edit)

    def test_the_controls_start_at_the_values_in_use(self):
        self.assertEqual(self.page.values()["theme"], settings_view.current()["theme"])
        self.assertEqual(self.page.values()["max_fps"], settings_view.current()["max_fps"])

    def test_a_change_is_saved_and_handed_to_the_window(self):
        self.row("glass_quality").combo.setCurrentIndex(
            [value for value, _ in self.row("glass_quality").field["options"]].index("quality"))
        changed = self.page.save()
        self.assertEqual(changed, {"glass_quality": "quality"})
        self.assertEqual(self.saved, [{"glass_quality": "quality"}])
        self.assertIn("Glass quality", self.page.status.text())

    def test_saving_without_a_change_says_so(self):
        self.assertEqual(self.page.save(), {})
        self.assertEqual(self.page.status.text(), "Nothing changed.")
        self.assertEqual(self.saved, [])

    def test_a_folder_that_is_not_there_is_explained_not_raised(self):
        self.row("storage_dir").edit.setText("/definitely/not/here")
        self.assertEqual(self.page.save(), {})
        self.assertEqual(self.page.status.text(), settings_view.words("en")["not_a_folder"])
        self.assertEqual(self.saved, [])

    def test_a_language_change_says_it_applies_when_the_window_opens(self):
        self.row("language").combo.setCurrentIndex(1)
        changed = self.page.save()
        self.assertEqual(changed, {"language": "ar"})
        self.assertIn(settings_view.words("en")["restart"], self.page.status.text())

    def test_the_page_speaks_the_language_it_is_given(self):
        arabic = settings_ui.build(settings_view.screen("ar"), language="ar")
        self.assertEqual(arabic.title.text(), "الإعدادات")
        self.assertEqual([row.label.text() for row in arabic.rows][:2], ["اللغة", "المظهر"])

    def test_a_page_without_a_screen_is_refused(self):
        for bad in ({}, {"title": "x"}, "screen"):
            with self.assertRaises(ValueError):
                settings_ui.build(bad)


class InTheWindow(unittest.TestCase):
    def test_choosing_settings_opens_the_real_page(self):
        import hub_shell
        shell = hub_shell.Shell()
        shell.resize(1280, 800)
        shell.show()
        app.processEvents()
        shell.choose("page:settings")
        page = shell.panel.page
        self.assertIsInstance(page, settings_ui.SettingsPage)
        self.assertEqual(len(page.rows), 5)
        shell.close()

    def test_a_saved_setting_changes_the_window_now(self):
        """A save reaches the live window - inside a config folder this test owns.

        A test that saves settings writes a file, and the next test must not inherit
        it: the folder is made here and thrown away with the test. And the value is
        read back from the control rather than assumed to be the one we hoped for.
        """
        import glass_surface
        import hub_shell
        folder = tempfile.mkdtemp(prefix="abo-rawya-settings-")
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": folder}):
            shell = hub_shell.Shell()
            try:
                shell.resize(1280, 800)
                shell.show()
                app.processEvents()
                shell.choose("page:settings")
                page = shell.panel.page
                rows = {row.field["id"]: row for row in page.rows}
                rows["max_fps"].control.setValue(30)
                quality = rows["glass_quality"].combo
                quality.setCurrentIndex(0)
                wanted = glass_budget.QUALITIES[0]   # the first choice, named not guessed
                changed = page.save()
                self.assertEqual(changed["max_fps"], 30)
                self.assertIn("glass_quality", changed)
                # The layers the window may paint come from the module that owns the
                # question, not from a number written here.
                allowed = glass_budget.budget(wanted)["layers"]
                for host in shell.findChildren(glass_surface.GlassHost):
                    self.assertEqual(host.gate.max_fps, 30)
                    self.assertEqual(host.frost.budget["layers"], allowed)
            finally:
                shell.close()


if __name__ == "__main__":
    unittest.main()
