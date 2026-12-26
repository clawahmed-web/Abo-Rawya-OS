"""First-screen shortcuts keep their icons, names, and layout."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

from bubble import Bubble
from bubble import SHADOW_MARGIN
from bubble_layout import ISLAND_EXPANDED_HEIGHT

app = QApplication.instance() or QApplication([])


class BubbleIconsTests(unittest.TestCase):
    def test_the_icons_and_labels_fit_in_english_and_arabic(self):
        for lang in ("en", "ar"):
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as directory:
                with patch.dict(os.environ, {"XDG_CONFIG_HOME": directory}):
                    preferences = Path(directory) / "abo-rawya/preferences.json"
                    preferences.parent.mkdir()
                    preferences.write_text(json.dumps({"interface_language": lang}), encoding="utf-8")
                    window = Bubble()
                    try:
                        window.show()
                        window.toggle_shortcuts()
                        app.processEvents()
                        self.assertEqual(len(window.shortcut_buttons), 4)
                        for button in window.shortcut_buttons.values():
                            self.assertTrue(button.text())
                            self.assertFalse(button.icon().pixmap(16, 16).isNull())
                            self.assertTrue(window.shortcuts.rect().contains(button.geometry()))
                        self.assertLessEqual(window.height(), ISLAND_EXPANDED_HEIGHT + 2 * SHADOW_MARGIN)
                    finally:
                        window.close()
                        app.processEvents()
