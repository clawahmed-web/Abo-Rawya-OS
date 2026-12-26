"""A read-only home must not take the desktop down.

A full disk, a root-owned config directory or a locked-down profile all look
the same to the app: preferences cannot be written. The windows still have to
open with defaults and the save action has to report the problem instead of
crashing.
"""
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QWidget
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

sys.path.insert(0, str(Path(__file__).resolve().parent))

app = QApplication.instance() or QApplication([])


class ReadOnlyHomeTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.home = Path(self._dir.name)
        self.config = self.home / "config"
        (self.config / "abo-rawya").mkdir(parents=True)
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(self.config)
        self.addCleanup(self._restore)

    def _restore(self):
        os.chmod(self.config / "abo-rawya", 0o700)
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous

    def test_preferences_fall_back_to_defaults(self):
        import preferences
        prefs = preferences.load()
        self.assertTrue(prefs["mascot_enabled"])
        self.assertEqual(prefs["mascot_size"], 96)

    def test_saving_into_a_read_only_directory_reports_instead_of_crashing(self):
        import preferences
        target = self.config / "abo-rawya"
        os.chmod(target, stat.S_IRUSR | stat.S_IXUSR)
        try:
            prefs = preferences.load()
            prefs["mascot_size"] = 120
            with self.assertRaises(OSError):
                preferences.save(prefs)
            self.assertEqual(preferences.load()["mascot_size"], 96,
                             "a failed save must not invent a value")
        finally:
            os.chmod(target, 0o700)

    def test_settings_shows_the_error_instead_of_losing_the_click(self):
        import settings
        target = self.config / "abo-rawya"
        os.chmod(target, stat.S_IRUSR | stat.S_IXUSR)
        try:
            window = settings.Settings()
            try:
                window.show()
                app.processEvents()
                window.apply()
                app.processEvents()
                text = window.status.text()
                self.assertTrue(text.strip(), "the save said nothing at all")
                self.assertNotIn("Restart", text,
                                 "the window claimed the settings were saved")
            finally:
                window.close()
                app.processEvents()
        finally:
            os.chmod(target, 0o700)

    def test_every_window_opens_without_a_writable_config(self):
        from test_desktop_smoke import _windows
        target = self.config / "abo-rawya"
        os.chmod(target, stat.S_IRUSR | stat.S_IXUSR)
        try:
            for name, module, class_name in _windows():
                with self.subTest(window=name):
                    window = getattr(module, class_name)()
                    try:
                        window.show()
                        app.processEvents()
                        self.assertTrue(window.isVisible(), f"{name} did not open")
                        self.assertFalse(window.grab().toImage().isNull(), f"{name} painted nothing")
                    finally:
                        window.close()
                        app.processEvents()
        finally:
            os.chmod(target, 0o700)


if __name__ == "__main__":
    unittest.main()
