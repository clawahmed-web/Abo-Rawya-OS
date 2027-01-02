"""Qt's own words follow the interface language: standard buttons, file dialogs, menus."""
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"))

try:  # a review job without Qt skips this module instead of failing it
    from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest("PyQt6 is required for this module: {}".format(exc))

import qt_texts  # noqa: E402

app = QApplication.instance() or QApplication([])


class QtSpeaksTheInterfaceLanguage(unittest.TestCase):
    def tearDown(self):
        qt_texts.install(app, "en")

    def test_the_arabic_set_is_on_this_build(self):
        found = qt_texts.available("ar")
        if not found:
            raise unittest.SkipTest("this Qt install ships no Arabic translations")
        self.assertTrue(any(os.path.basename(p).startswith("qtbase_") for p in found))

    def test_the_standard_buttons_are_arabic(self):
        if not qt_texts.available("ar"):
            raise unittest.SkipTest("this Qt install ships no Arabic translations")
        self.assertTrue(qt_texts.install(app, "ar"))
        box = QMessageBox(QMessageBox.Icon.Warning, "عنوان", "نص",
                          QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        said = [button.text() for button in box.buttons()]
        self.assertNotIn("OK", said)
        self.assertNotIn("Cancel", said)
        self.assertTrue(all(any("\u0600" <= c <= "\u06ff" for c in text) for text in said),
                        said)

    def test_the_file_dialog_is_arabic_too(self):
        if not qt_texts.available("ar"):
            raise unittest.SkipTest("this Qt install ships no Arabic translations")
        qt_texts.install(app, "ar")
        dialog = QFileDialog()
        said = [button.text() for button in dialog.findChildren(QPushButton)]
        self.assertTrue(said)
        self.assertFalse([t for t in said if t in ("Open", "Cancel", "Save")], said)

    def test_english_puts_qt_back(self):
        qt_texts.install(app, "ar")
        self.assertTrue(qt_texts.install(app, "en"))
        self.assertEqual(qt_texts.installed(), [])
        box = QMessageBox(QMessageBox.Icon.Warning, "t", "x",
                          QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        self.assertEqual([b.text() for b in box.buttons()], ["OK", "Cancel"])

    def test_installing_twice_does_not_stack_translators(self):
        if not qt_texts.available("ar"):
            raise unittest.SkipTest("this Qt install ships no Arabic translations")
        qt_texts.install(app, "ar")
        first = len(qt_texts.installed())
        qt_texts.install(app, "ar")
        self.assertEqual(len(qt_texts.installed()), first)


if __name__ == "__main__":
    unittest.main()
