"""Every desktop window has to open, paint and close without falling over.

This is the cheap net under the whole desktop: if a later change breaks a
window that nobody touched, this fails here instead of on the user's screen.
"""
import os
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

app = QApplication.instance() or QApplication([])


def _windows():
    """(name, module, class) for every window the desktop can open."""
    import android_manager
    import behavior_studio
    import bubble
    import defense_lab_ui
    import developer_studio
    import hub
    import install_profiles_ui
    import mascot
    import mascot_studio
    import playground
    import reader_window
    import runtime_window
    import settings
    import storage_preflight_ui
    import theme_editor
    import trash_window

    return [
        ("hub", hub, "Hub"),
        ("settings", settings, "Settings"),
        ("theme_editor", theme_editor, "ThemeEditor"),
        ("trash_window", trash_window, "TrashWindow"),
        ("runtime_window", runtime_window, "RuntimeWindow"),
        ("mascot_studio", mascot_studio, "MascotStudio"),
        ("android_manager", android_manager, "AndroidManager"),
        ("behavior_studio", behavior_studio, "BehaviorStudio"),
        ("developer_studio", developer_studio, "DeveloperStudio"),
        ("reader_window", reader_window, "ReaderWindow"),
        ("playground", playground, "Playground"),
        ("storage_preflight", storage_preflight_ui, "StoragePreflightDialog"),
        ("installation_modes", install_profiles_ui, "InstallationModes"),
        ("defensive_lab", defense_lab_ui, "DefensiveLab"),
        ("bubble", bubble, "Bubble"),
        ("mascot", mascot, "Mascot"),
    ]


class DesktopSmokeTests(unittest.TestCase):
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

    def test_every_window_opens_paints_and_closes(self):
        for name, module, class_name in _windows():
            with self.subTest(window=name):
                window = getattr(module, class_name)()
                try:
                    timer = getattr(window, "timer", None)
                    window.show()
                    app.processEvents()
                    self.assertTrue(window.isVisible(), f"{name} did not become visible")
                    image = window.grab().toImage()
                    self.assertFalse(image.isNull(), f"{name} painted nothing")
                    self.assertGreater(image.width(), 0)
                    self.assertGreater(image.height(), 0)
                    self.assertGreaterEqual(len(window.findChildren(QWidget)), 0)
                    if timer is not None:
                        timer.stop()
                finally:
                    window.close()
                    app.processEvents()
                self.assertFalse(window.isVisible(), f"{name} did not close")

    def test_every_window_has_a_title(self):
        for name, module, class_name in _windows():
            with self.subTest(window=name):
                window = getattr(module, class_name)()
                try:
                    self.assertTrue(window.windowTitle().strip(), f"{name} has no title")
                finally:
                    window.close()


if __name__ == "__main__":
    unittest.main()
