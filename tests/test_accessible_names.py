"""Every control has to say what it is.

A screen reader announces the accessible name. A button whose only label is a
symbol, or a field whose label lives in a form row, has no name unless the code
sets one, and the accessibility gate in the release standards asks for readable
labels in both languages.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QLineEdit,
                                 QPushButton, QSpinBox, QWidget)
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])

INTERACTIVE = (QPushButton, QComboBox, QLineEdit, QSpinBox, QCheckBox)


def _name(widget):
    name = (widget.accessibleName() or "").strip()
    if name:
        return name
    text = (getattr(widget, "text", lambda: "")() or "").strip()
    if text:
        return text
    placeholder = (getattr(widget, "placeholderText", lambda: "")() or "").strip()
    return placeholder


class AccessibleNameTests(unittest.TestCase):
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

    def test_every_control_has_a_name(self):
        from test_desktop_smoke import _windows
        nameless = []
        for window_name, module, class_name in _windows():
            window = getattr(module, class_name)()
            try:
                window.show()
                app.processEvents()
                for widget in window.findChildren(QWidget):
                    if not isinstance(widget, INTERACTIVE) or not widget.isVisible():
                        continue
                    if widget.objectName() in ("qt_spinbox_lineedit", "qt_spinbox_buttons"):
                        continue
                    if not _name(widget):
                        nameless.append(f"{window_name}: {type(widget).__name__} with no name")
            finally:
                window.close()
                app.processEvents()
        self.assertEqual(nameless, [], "controls a screen reader cannot name:\n" + "\n".join(nameless))

    def test_names_are_arabic_when_the_interface_is_arabic(self):
        import json
        path = Path(os.environ["XDG_CONFIG_HOME"]) / "abo-rawya" / "preferences.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"interface_language": "ar"}), encoding="utf-8")
        english = []
        for window_name, module, class_name in (("settings", __import__("settings"), "Settings"),):
            window = getattr(module, class_name)()
            try:
                window.show()
                app.processEvents()
                for widget in window.findChildren(QWidget):
                    if not isinstance(widget, INTERACTIVE) or not widget.isVisible():
                        continue
                    if widget.objectName() in ("qt_spinbox_lineedit", "qt_spinbox_buttons"):
                        continue
                    name = _name(widget)
                    if name and not any("\u0600" <= ch <= "\u06ff" for ch in name):
                        english.append(f"{window_name}: '{name[:30]}' is not Arabic")
            finally:
                window.close()
                app.processEvents()
        self.assertEqual(english, [], "English names in Arabic mode:\n" + "\n".join(english))


if __name__ == "__main__":
    unittest.main()
