"""The app starts in the shell window; the old hub body is still there."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QWidget
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hub  # noqa: E402

app = QApplication.instance() or QApplication([])


class StartWindowTests(unittest.TestCase):
    def test_the_window_is_the_shell(self):
        import hub_shell
        self.assertIs(hub.window_factory(), hub_shell.Shell)

    def test_build_window_gives_the_shell_with_its_palette_path(self):
        window = hub.build_window()
        try:
            self.assertIsInstance(window, QWidget)
            self.assertTrue(callable(getattr(window, "choose", None)))
            self.assertTrue(callable(getattr(window, "open_palette", None)))
        finally:
            window.deleteLater()

    def test_the_old_hub_body_is_still_available(self):
        self.assertTrue(issubclass(hub.Hub, QWidget))

    def test_main_shows_the_built_window_and_not_the_bare_hub(self):
        shown = []

        class FakeApp:
            def __init__(self, argv):
                self.argv = argv

            def setWindowIcon(self, icon):
                pass

            def exec(self):
                return 0

        class FakeWindow:
            def show(self):
                shown.append("show")

        import first_boot_gate
        with mock.patch.object(hub, "QApplication", FakeApp), \
                mock.patch.object(first_boot_gate, "needs_setup", lambda path=None: False), \
                mock.patch.object(hub, "build_window", lambda: FakeWindow()), \
                mock.patch.object(hub, "Hub") as bare_hub, \
                mock.patch.object(hub, "load", lambda: {"file_manager_setup_done": True}), \
                mock.patch.object(hub.navlog, "since_start", lambda *a, **k: None):
            self.assertEqual(hub.main(), 0)
        self.assertEqual(shown, ["show"])
        self.assertFalse(bare_hub.called)

    def test_main_runs_the_setup_dialog_once_when_it_is_not_done(self):
        opened = []

        class FakeApp:
            def __init__(self, argv):
                pass

            def setWindowIcon(self, icon):
                pass

            def exec(self):
                return 0

        class FakeWindow:
            def show(self):
                pass

        class FakeSetup:
            def __init__(self, parent=None):
                opened.append(parent)

            def exec(self):
                return 0

        import first_boot_gate
        with mock.patch.object(hub, "QApplication", FakeApp), \
                mock.patch.object(first_boot_gate, "needs_setup", lambda path=None: False), \
                mock.patch.object(hub, "build_window", lambda: FakeWindow()), \
                mock.patch.object(hub, "FileManagerSetup", FakeSetup), \
                mock.patch.object(hub, "load", lambda: {"file_manager_setup_done": False}), \
                mock.patch.object(hub.navlog, "since_start", lambda *a, **k: None):
            hub.main()
        self.assertEqual(len(opened), 1)


    def test_a_machine_that_was_never_set_up_is_asked_first(self):
        """The questions come before the hub, and the hub does not open behind them."""
        shown = []
        built = []

        class FakeApp:
            def __init__(self, argv):
                pass

            def setWindowIcon(self, icon):
                pass

            def exec(self):
                return 0

        class FakeSetupWindow:
            def resize(self, *size):
                pass

            def show(self):
                shown.append("setup")

            def close(self):
                pass

        import first_boot_gate
        import first_boot_window
        with mock.patch.object(hub, "QApplication", FakeApp), \
                mock.patch.object(first_boot_gate, "needs_setup", lambda path=None: True), \
                mock.patch.object(first_boot_window, "build",
                                  lambda *a, **k: FakeSetupWindow()), \
                mock.patch.object(hub, "build_window", lambda: built.append("hub")), \
                mock.patch.object(hub.navlog, "since_start", lambda *a, **k: None):
            hub.main()
        self.assertEqual(shown, ["setup"])
        self.assertEqual(built, [])


if __name__ == "__main__":
    unittest.main()
