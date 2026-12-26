"""Windows have to stay usable on a small screen and in Arabic.

The distro has to run on a 1024x600 netbook-class panel as well as a big
desktop, and Arabic labels are longer than their English counterparts. This
checks the two things a user would hit first: a window that cannot fit on the
screen at all, and text that is cut off inside its own widget.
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
    from PyQt6.QtWidgets import (QAbstractScrollArea, QApplication, QLabel,
                                 QPushButton, QWidget)
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_desktop_smoke import _windows  # noqa: E402  (same window inventory)

app = QApplication.instance() or QApplication([])

SMALL = (1024, 600)
# Overlays size themselves to their content and never fill the screen.
OVERLAYS = {"bubble", "mascot"}


def _inside_scroll_area(widget):
    """Scrolled content is meant to be taller or wider than its viewport."""
    parent = widget.parentWidget()
    while parent is not None:
        if parent.objectName() == "qt_scrollarea_viewport":
            return True
        parent = parent.parentWidget()
    return False


def _visible_children(window):
    for child in window.findChildren(QWidget):
        if child.isVisible() and child.width() > 0 and child.height() > 0:
            yield child


class NarrowLayoutTests(unittest.TestCase):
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

    def _write_prefs(self, **values):
        import json
        path = Path(os.environ["XDG_CONFIG_HOME"]) / "abo-rawya" / "preferences.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(values), encoding="utf-8")

    def _open(self, module, class_name):
        window = getattr(module, class_name)()
        window.resize(*SMALL)
        window.show()
        app.processEvents()
        return window

    def test_every_window_fits_a_1024x600_screen(self):
        for name, module, class_name in _windows():
            if name in OVERLAYS:
                continue
            with self.subTest(window=name):
                window = self._open(module, class_name)
                try:
                    hint = window.minimumSizeHint()
                    self.assertLessEqual(
                        hint.width(), SMALL[0],
                        f"{name} needs {hint.width()}px of width, screen has {SMALL[0]}")
                    self.assertLessEqual(
                        hint.height(), SMALL[1],
                        f"{name} needs {hint.height()}px of height, screen has {SMALL[1]}")
                finally:
                    window.close()
                    app.processEvents()

    def test_no_button_or_single_line_label_is_clipped(self):
        clipped = []
        for name, module, class_name in _windows():
            window = self._open(module, class_name)
            try:
                for child in _visible_children(window):
                    if not isinstance(child, (QPushButton, QLabel)):
                        continue
                    text = (child.text() if hasattr(child, "text") else "") or ""
                    if not text.strip():
                        continue
                    if isinstance(child, QLabel) and child.wordWrap():
                        continue  # it reflows instead of clipping
                    needed = child.sizeHint().width()
                    if needed > child.width() + 2:
                        clipped.append(f"{name}: {type(child).__name__} "
                                       f"'{text[:40]}' wants {needed}px, has {child.width()}px")
            finally:
                window.close()
                app.processEvents()
        self.assertEqual(clipped, [], "clipped text:\n" + "\n".join(clipped))

    def test_arabic_windows_also_fit_and_are_not_clipped(self):
        """Arabic labels are longer than the English ones they replace."""
        self._write_prefs(interface_language="ar")
        clipped = []
        for name, module, class_name in _windows():
            window = self._open(module, class_name)
            try:
                if name not in OVERLAYS:
                    hint = window.minimumSizeHint()
                    if hint.width() > SMALL[0] or hint.height() > SMALL[1]:
                        clipped.append(f"{name}: needs {hint.width()}x{hint.height()} in Arabic")
                for child in _visible_children(window):
                    if not isinstance(child, (QPushButton, QLabel)):
                        continue
                    text = (child.text() if hasattr(child, "text") else "") or ""
                    if not text.strip():
                        continue
                    if isinstance(child, QLabel) and child.wordWrap():
                        continue
                    if child.sizeHint().width() > child.width() + 2:
                        clipped.append(f"{name}: '{text[:30]}' wants "
                                       f"{child.sizeHint().width()}px, has {child.width()}px")
            finally:
                window.close()
                app.processEvents()
        self.assertEqual(clipped, [], "Arabic layout problems:\n" + "\n".join(clipped))

    def test_no_visible_widget_escapes_its_parent(self):
        escaped = []
        for name, module, class_name in _windows():
            window = self._open(module, class_name)
            try:
                for child in _visible_children(window):
                    parent = child.parentWidget()
                    if parent is None or _inside_scroll_area(child):
                        continue
                    if child.x() < -1 or child.y() < -1:
                        escaped.append(f"{name}: {type(child).__name__} at {child.x()},{child.y()}")
                    elif (child.x() + child.width()) > parent.width() + 2:
                        escaped.append(f"{name}: {type(child).__name__} runs "
                                       f"{child.x() + child.width() - parent.width()}px past its parent")
                    elif (child.y() + child.height()) > parent.height() + 2:
                        escaped.append(f"{name}: {type(child).__name__} runs "
                                       f"{child.y() + child.height() - parent.height()}px below its parent")
            finally:
                window.close()
                app.processEvents()
        self.assertEqual(escaped, [], "widgets outside their parent:\n" + "\n".join(escaped))


if __name__ == "__main__":
    unittest.main()
