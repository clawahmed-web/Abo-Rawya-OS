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
    from PyQt6.QtCore import Qt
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

    def test_the_file_dialog_has_no_english_label_left(self):
        dialog = qt_texts.file_dialog(None, "Choose a folder", "/tmp", language="ar")
        from PyQt6.QtWidgets import QLabel
        said = [label.text() for label in dialog.findChildren(QLabel)]
        self.assertIn("المكان:", said)
        self.assertIn("نوع الملف:", said)
        self.assertIn("اسم الملف:", said)
        self.assertNotIn("Look in:", said)
        self.assertNotIn("Files of type:", said)

    def test_the_type_column_is_arabic(self):
        # The dialog fills that column from its icon provider, and Qt has no Arabic for
        # the words at all, so the provider is where the language has to be answered.
        from PyQt6.QtCore import QFileInfo
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            words = qt_texts._Words("ar")
            self.assertEqual(words.type(QFileInfo(folder)), "مجلد")
            english = qt_texts._Words("en")
            self.assertEqual(english.type(QFileInfo(folder)), "Folder")

    def test_the_dialog_hands_the_column_its_own_words(self):
        dialog = qt_texts.file_dialog(None, "اختيار", "/tmp", language="ar")
        self.assertTrue(getattr(dialog, "_icon_words", None) is not None)
        self.assertEqual(dialog._icon_words.language, "ar")
        dialog.deleteLater()

    def test_the_filter_box_keeps_an_arrow_and_a_clear_word(self):
        dialog = qt_texts.file_dialog(None, "اختيار", "/tmp", language="ar")
        sheet = dialog.styleSheet()
        self.assertIn("down-arrow", sheet)
        self.assertIn("combo-arrow-on-", sheet)
        self.assertNotIn("border-top: 7px solid", sheet)  # the box Qt drew instead of a triangle
        dialog.deleteLater()

    def test_the_date_column_has_room(self):
        dialog = qt_texts.file_dialog(None, "اختيار", "/tmp", language="ar")
        dialog.show()
        app.processEvents()
        from PyQt6.QtWidgets import QTreeView
        views = dialog.findChildren(QTreeView)
        self.assertTrue(views)
        self.assertGreaterEqual(views[0].columnWidth(3), 140)
        dialog.close()

    def test_the_file_dialog_is_right_to_left_in_arabic(self):
        dialog = qt_texts.file_dialog(None, "Choose a folder", "/tmp", language="ar")
        self.assertEqual(dialog.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        english = qt_texts.file_dialog(None, "Choose a folder", "/tmp", language="en")
        self.assertEqual(english.layoutDirection(), Qt.LayoutDirection.LeftToRight)

    def test_a_cancelled_dialog_chooses_nothing(self):
        original = QFileDialog.exec
        QFileDialog.exec = lambda self: QFileDialog.DialogCode.Rejected
        try:
            self.assertEqual(qt_texts.open_folder(None, "Choose a folder", "/tmp"), "")
            self.assertEqual(qt_texts.open_file(None, "Choose a file", "/tmp"), "")
            self.assertEqual(qt_texts.save_file(None, "Save", "/tmp"), "")
        finally:
            QFileDialog.exec = original

    def test_a_chosen_folder_comes_back(self):
        original_exec, original_files = QFileDialog.exec, QFileDialog.selectedFiles
        QFileDialog.exec = lambda self: QFileDialog.DialogCode.Accepted
        QFileDialog.selectedFiles = lambda self: ["/tmp/chosen"]
        try:
            self.assertEqual(qt_texts.open_folder(None, "Choose a folder", "/tmp"), "/tmp/chosen")
        finally:
            QFileDialog.exec, QFileDialog.selectedFiles = original_exec, original_files

    def test_a_folder_that_does_not_exist_does_not_raise(self):
        dialog = qt_texts.file_dialog(None, "Choose a folder", "/no/such/folder/anywhere")
        self.assertTrue(dialog.directory().path())
        dialog.deleteLater()

    def test_the_save_dialog_asks_where_to_write(self):
        dialog = qt_texts.file_dialog(None, "Save", "/tmp", mode="save")
        self.assertEqual(dialog.acceptMode(), QFileDialog.AcceptMode.AcceptSave)
        dialog.deleteLater()

    def test_the_audit_catches_a_dialog_built_behind_the_helper(self):
        import tempfile
        sys.path.insert(0, str(ROOT / "scripts"))
        import ui_language_audit
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "screen.py").write_text(
                "from PyQt6.QtWidgets import QFileDialog\n"
                "def pick():\n"
                "    return QFileDialog.getOpenFileName(None, 'Choose')\n", encoding="utf-8")
            kinds = [f["kind"] for f in ui_language_audit.scan(folder)]
        self.assertIn("static_file_dialog", kinds)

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
