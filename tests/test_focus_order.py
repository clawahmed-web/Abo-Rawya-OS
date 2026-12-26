"""Every control has to be reachable with Tab alone.

The windows that scroll their controls (settings, theme editor, defensive lab)
put those controls inside a scroll area, and a scroll area can swallow the tab
chain. These tests walk the focus with Tab and require every enabled control to
get focus, so a keyboard user can still reach Save, or the language picker.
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
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import (QAbstractSpinBox, QApplication, QCheckBox, QComboBox,
                                 QDoubleSpinBox, QLineEdit, QPushButton, QSpinBox,
                                 QWidget)
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])

CONTROLS = (QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton)
# A window with a long form needs a long walk; this is generous on purpose.
MAX_TABS = 120


def _windows():
    import defense_lab_ui
    import settings
    import theme_editor
    return [("settings", settings, "Settings"),
            ("theme_editor", theme_editor, "ThemeEditor"),
            ("defensive_lab", defense_lab_ui, "DefensiveLab")]


class FocusOrderTests(unittest.TestCase):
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

    def _reachable(self, window):
        window.show()
        window.activateWindow()
        app.processEvents()
        seen = set()
        for _ in range(MAX_TABS):
            QTest.keyClick(window, Qt.Key.Key_Tab)
            app.processEvents()
            widget = QApplication.focusWidget()
            if widget is None:
                continue
            seen.add(widget)
            if len(seen) > MAX_TABS:
                break
        return seen

    def test_tab_reaches_every_control(self):
        for name, module, class_name in _windows():
            with self.subTest(window=name):
                window = getattr(module, class_name)()
                try:
                    reachable = self._reachable(window)
                    missing = [w for w in window.findChildren(QWidget)
                               if isinstance(w, CONTROLS) and w.isVisible()
                               and w.isEnabled() and not w.focusPolicy() == Qt.FocusPolicy.NoFocus
                               and not isinstance(w.parentWidget(), QAbstractSpinBox)
                               and w not in reachable]
                    labels = ", ".join(
                        f"{type(w).__name__}('{(getattr(w, 'text', lambda: '')() or '')[:24]}')"
                        for w in missing[:8])
                    self.assertEqual(missing, [], f"{name}: unreachable by Tab: {labels}")
                finally:
                    window.close()
                    app.processEvents()

    def test_tab_does_not_get_stuck(self):
        for name, module, class_name in _windows():
            with self.subTest(window=name):
                window = getattr(module, class_name)()
                try:
                    window.show()
                    app.processEvents()
                    visited = []
                    for _ in range(12):
                        QTest.keyClick(window, Qt.Key.Key_Tab)
                        app.processEvents()
                        widget = QApplication.focusWidget()
                        visited.append(widget)
                    distinct = {id(w) for w in visited if w is not None}
                    self.assertGreater(len(distinct), 1, f"{name}: focus never moved")
                finally:
                    window.close()
                    app.processEvents()


if __name__ == "__main__":
    unittest.main()
