"""Keyboard access to the workspace: focus, arrow navigation and search.

The desktop has to be usable without a mouse, which the accessibility gate in
the release standards asks for. These tests pin the behaviour that makes that
true today.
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
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeySequence
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hub  # noqa: E402
import preferences  # noqa: E402

app = QApplication.instance() or QApplication([])


class KeyboardAccessTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._dir.name
        self.addCleanup(self._restore)
        self.window = hub.Hub(launcher=lambda program, arguments: (True, 0))
        self.window.show()
        app.processEvents()
        self.addCleanup(self.window.close)

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous

    def test_every_tile_can_take_focus_and_says_its_name(self):
        for label, button in self.window.buttons.items():
            self.assertNotEqual(button.focusPolicy(), Qt.FocusPolicy.NoFocus)
            self.assertEqual(button.accessibleName(), label)
            self.assertTrue(button.text())

    def test_arrow_keys_walk_the_tiles(self):
        tiles = self.window.focus_tiles()
        tiles[0].setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        QTest.keyClick(self.window, Qt.Key.Key_Right)
        app.processEvents()
        self.assertIs(self.window.focusWidget(), tiles[1])
        QTest.keyClick(self.window, Qt.Key.Key_Left)
        app.processEvents()
        self.assertIs(self.window.focusWidget(), tiles[0])

    def test_down_moves_a_whole_row(self):
        tiles = self.window.focus_tiles()
        columns = {"grid": 3, "list": 1, "compact": 4}[self.window.theme.layout]
        self.assertGreater(len(tiles), columns)
        tiles[0].setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        QTest.keyClick(self.window, Qt.Key.Key_Down)
        app.processEvents()
        self.assertIs(self.window.focusWidget(), tiles[columns])

    def test_focus_never_leaves_the_tiles_at_the_edges(self):
        tiles = self.window.focus_tiles()
        tiles[0].setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        QTest.keyClick(self.window, Qt.Key.Key_Up)
        app.processEvents()
        self.assertIs(self.window.focusWidget(), tiles[0])

    def test_control_f_focuses_the_search_box(self):
        self.window.buttons[list(self.window.buttons)[0]].setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        QTest.keySequence(self.window, QKeySequence.StandardKey.Find)
        app.processEvents()
        self.assertIs(self.window.focusWidget(), self.window.search)

    def test_escape_clears_the_search_and_restores_every_tile(self):
        self.window.search.setText("Studio")
        self.window.filter_apps("Studio")
        app.processEvents()
        self.assertLess(len(self.window.focus_tiles()), len(self.window.buttons))
        self.window.search.setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        QTest.keyClick(self.window.search, Qt.Key.Key_Escape)
        app.processEvents()
        self.assertEqual(self.window.search.text(), "")
        self.assertEqual(len(self.window.focus_tiles()), len(self.window.buttons))

    def test_enter_opens_the_focused_tile(self):
        opened = []
        self.window.launcher = lambda program, arguments: opened.append((program, arguments)) or (True, 0)
        label = list(self.window.buttons)[1]
        button = self.window.buttons[label]
        button.setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        QTest.keyClick(button, Qt.Key.Key_Space)
        app.processEvents()
        self.assertEqual(len(opened), 1)
        self.assertEqual(opened[0][0], hub.APPS[label][0])

    def test_the_focused_control_is_visible_in_the_theme(self):
        self.assertIn(":focus", self.window.styleSheet())
        self.assertIn("border:2px solid " + self.window.theme.text, self.window.styleSheet())
        other = next(t for t in self.window.themes.values() if t.id != self.window.theme.id)
        self.window.apply_theme(other)
        self.assertIn("border:2px solid " + other.text, self.window.styleSheet())


if __name__ == "__main__":
    unittest.main()


class OtherWindowKeyboardTests(unittest.TestCase):
    """The same promise for the two windows a keyboard user meets next."""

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

    def test_escape_closes_settings(self):
        import settings
        window = settings.Settings()
        window.show()
        app.processEvents()
        self.assertTrue(window.isVisible())
        QTest.keyClick(window, Qt.Key.Key_Escape)
        app.processEvents()
        self.assertFalse(window.isVisible())

    def test_control_s_saves_settings(self):
        import settings
        window = settings.Settings()
        window.show()
        app.processEvents()
        QTest.keySequence(window, QKeySequence.StandardKey.Save)
        app.processEvents()
        window.close()
        self.assertTrue(preferences.config_path().is_file())

    def test_the_save_button_announces_itself(self):
        import settings
        window = settings.Settings()
        self.addCleanup(window.close)
        from PyQt6.QtWidgets import QPushButton
        named = [b.accessibleName() for b in window.findChildren(QPushButton) if b.accessibleName()]
        self.assertTrue(named, "at least one button must announce itself")
        self.assertIn(named[0], [b.text() for b in window.findChildren(QPushButton)])

    def test_escape_closes_the_trash_window(self):
        import trash_window
        window = trash_window.TrashWindow()
        window.show()
        app.processEvents()
        self.assertTrue(window.isVisible())
        QTest.keyClick(window, Qt.Key.Key_Escape)
        app.processEvents()
        self.assertFalse(window.isVisible())


class WindowWiringTests(unittest.TestCase):
    """Each window script must hand itself the keyboard behaviour it promises."""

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

    def _run_main_capturing(self, module, class_name):
        from PyQt6.QtWidgets import QApplication
        captured = []
        original_class = getattr(module, class_name)
        original_exec = QApplication.exec
        original_app = module.QApplication

        def factory(*args, **kwargs):
            window = original_class(*args, **kwargs)
            captured.append(window)
            return window

        setattr(module, class_name, factory)
        module.QApplication = lambda *a, **k: QApplication.instance() or QApplication([])
        QApplication.exec = lambda self=None: 0
        try:
            module.main()
        finally:
            QApplication.exec = original_exec
            module.QApplication = original_app
            setattr(module, class_name, original_class)
        self.assertEqual(len(captured), 1)
        return captured[0]

    def test_the_theme_editor_closes_on_escape_and_saves_on_control_s(self):
        import theme_editor
        window = self._run_main_capturing(theme_editor, "ThemeEditor")
        self.addCleanup(window.close)
        self.assertTrue(getattr(window, "_escape_installed", False))
        self.assertTrue(getattr(window, "_save_installed", False))
        window.show()
        app.processEvents()
        QTest.keyClick(window, Qt.Key.Key_Escape)
        app.processEvents()
        self.assertFalse(window.isVisible())

    def test_the_playground_closes_on_escape(self):
        import playground
        window = self._run_main_capturing(playground, "Playground")
        self.addCleanup(window.close)
        self.assertTrue(getattr(window, "_escape_installed", False))
        window.show()
        app.processEvents()
        QTest.keyClick(window, Qt.Key.Key_Escape)
        app.processEvents()
        self.assertFalse(window.isVisible())

    def test_the_helper_never_installs_twice(self):
        import window_keys
        import playground
        window = playground.Playground()
        self.addCleanup(window.close)
        window_keys.install(window)
        first = window.keyPressEvent
        window_keys.install(window)
        self.assertIs(window.keyPressEvent, first)


class SearchBehaviourTests(unittest.TestCase):
    """Search has to work in the language the user is reading."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._dir.name
        self.addCleanup(self._restore)
        import localization
        localization.save_language("ar")
        self.window = hub.Hub(launcher=lambda program, arguments: (True, 0))
        self.window.show()
        app.processEvents()
        self.addCleanup(self.window.close)

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous

    def test_an_arabic_name_finds_its_app(self):
        label = "Mascot Studio"
        arabic = self.window.buttons[label].text()
        self.assertTrue(arabic.strip())
        self.window.search.setText(arabic)
        self.window.filter_apps(arabic)
        app.processEvents()
        visible = [name for name, button in self.window.buttons.items() if button.isVisible()]
        self.assertIn(label, visible)

    def test_search_ignores_case(self):
        self.window.filter_apps("mascot")
        app.processEvents()
        lower = {name for name, button in self.window.buttons.items() if button.isVisible()}
        self.window.filter_apps("MASCOT")
        app.processEvents()
        upper = {name for name, button in self.window.buttons.items() if button.isVisible()}
        self.assertEqual(lower, upper)
        self.assertTrue(lower)

    def test_a_search_with_no_match_leaves_no_tiles(self):
        self.window.filter_apps("zzzz-not-an-app")
        app.processEvents()
        self.assertEqual([n for n, b in self.window.buttons.items() if b.isVisible()], [])

    def test_clearing_the_search_brings_everything_back(self):
        self.window.filter_apps("Mascot")
        app.processEvents()
        self.window.search.setText("")
        self.window.filter_apps("")
        app.processEvents()
        self.assertEqual(len([b for b in self.window.buttons.values() if b.isVisible()]),
                         len(self.window.buttons))
