"""The island has to survive Arabic and a 200% font without cutting anything.

The owner's acceptance test is the Arabic interface at 200% zoom with nothing
clipped. Layout bugs of that kind do not raise: a label simply loses its last
word. This walks the real widget at both languages and both zoom levels and
fails when a visible control is narrower than the width it asks for.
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
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication, QWidget
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])

import localization  # noqa: E402
from bubble import Island  # noqa: E402


class IslandZoomTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.previous = {key: os.environ.get(key) for key in ("XDG_CONFIG_HOME", "XDG_DATA_HOME")}
        os.environ["XDG_CONFIG_HOME"] = self.scratch.name
        os.environ["XDG_DATA_HOME"] = self.scratch.name
        self.base = QFont(app.font())

    def tearDown(self):
        for key, value in self.previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        app.setFont(self.base)
        self.scratch.cleanup()

    def build(self, language, scale):
        localization.save_language(language)
        font = QFont(self.base)
        font.setPointSizeF(self.base.pointSizeF() * scale)
        app.setFont(font)
        island = Island()
        island.show()
        app.processEvents()
        return island

    def clipped(self, island):
        problems = []
        for child in island.findChildren(QWidget):
            if child.isHidden():
                continue
            hint = child.sizeHint()
            if hint.width() > 0 and child.width() < hint.width() - 1:
                problems.append((child.metaObject().className(),
                                 (getattr(child, "text", lambda: "")() or "")[:24],
                                 child.width(), hint.width()))
        return problems

    def test_nothing_is_clipped_in_either_language_at_200_percent(self):
        widths = {}
        for language in ("ar", "en"):
            for scale in (1.0, 2.0):
                island = self.build(language, scale)
                try:
                    for shape in ("collapsed", "expanded"):
                        island.apply_shape(shape, force=True)
                        island.adjustSize()
                        app.processEvents()
                        with self.subTest(language=language, scale=scale, shape=shape):
                            self.assertEqual(self.clipped(island), [])
                        if shape == "expanded":
                            widths[(language, scale)] = island.width()
                finally:
                    island.close()
        for language in ("ar", "en"):
            self.assertGreater(widths[(language, 2.0)], widths[(language, 1.0)],
                               "a doubled font has to widen the island, not squeeze the text")

    def test_arabic_is_right_to_left(self):
        from PyQt6.QtCore import Qt
        island = self.build("ar", 1.0)
        try:
            self.assertEqual(island.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        finally:
            island.close()


if __name__ == "__main__":
    unittest.main()
