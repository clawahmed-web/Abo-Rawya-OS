"""Qt's own words follow the interface language: standard buttons, file dialogs, menus."""
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"))

try:  # a review job without Qt skips this module instead of failing it
    from PyQt6.QtCore import Qt, QTimer
    from PyQt6.QtWidgets import (QApplication, QComboBox, QDialogButtonBox, QFileDialog, QMessageBox,
                             QPushButton)
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest("PyQt6 is required for this module: {}".format(exc))

import hub as hub_module  # noqa: E402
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
        # patched through mock: putting the descriptor back by hand leaves the class
        # with an `exec` that refuses a subclass, and the next test pays for it
        with mock.patch.object(QFileDialog, "exec", lambda self: QFileDialog.DialogCode.Rejected):
            self.assertEqual(qt_texts.open_folder(None, "Choose a folder", "/tmp"), "")
            self.assertEqual(qt_texts.open_file(None, "Choose a file", "/tmp"), "")
            self.assertEqual(qt_texts.save_file(None, "Save", "/tmp"), "")

    def test_a_chosen_folder_comes_back(self):
        with mock.patch.object(QFileDialog, "exec", lambda self: QFileDialog.DialogCode.Accepted), \
                mock.patch.object(QFileDialog, "selectedFiles", lambda self: ["/tmp/chosen"]):
            self.assertEqual(qt_texts.open_folder(None, "Choose a folder", "/tmp"), "/tmp/chosen")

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


class TheDateColumnIsADate(unittest.TestCase):
    """Qt writes its file model's date through the system locale, and reads that once.

    With no time locale set the cell reads `13:33 2026 12 29`: four numbers in a row
    under a column called "date modified". The program settles LC_TIME before the
    application object exists, so Qt's own model writes `29/12/2026 13:33`.
    """

    PROBE = (
        "import sys, tempfile\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, {module!r})\n"
        "import qt_texts\n"
        "{settle}"
        "from PyQt6.QtWidgets import QApplication, QTreeView\n"
        "app = QApplication([])\n"
        "base = Path(tempfile.mkdtemp())\n"
        "(base / 'beta').mkdir()\n"
        "dialog = qt_texts.file_dialog(None, 'x', str(base), language='ar')\n"
        "dialog.show()\n"
        "import time\n"
        "for _ in range(40):\n"
        "    app.processEvents(); time.sleep(0.01)\n"
        "view = dialog.findChildren(QTreeView)[0]\n"
        "print(view.model().index(0, 3).data())\n"
    )

    def _probe(self, settle):
        env = {k: v for k, v in os.environ.items() if k not in ("LC_TIME", "LC_ALL")}
        env["LANG"] = "C.UTF-8"
        env["QT_QPA_PLATFORM"] = "offscreen"
        script = self.PROBE.format(
            module=str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"),
            settle="qt_texts.ensure_date_locale()\n" if settle else "")
        done = subprocess.run([sys.executable, "-c", script], env=env,
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        return done.stdout.strip().splitlines()[-1]

    def test_the_cell_reads_day_month_year_and_a_time(self):
        said = self._probe(settle=True)
        self.assertRegex(said, r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}$")
        self.assertTrue(said.isascii(), "the digits have to be the ones people read here")

    def test_without_the_settled_locale_it_is_four_numbers_in_a_row(self):
        said = self._probe(settle=False)
        self.assertNotRegex(said, r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}$")

    def test_an_existing_time_locale_is_left_alone(self):
        was = os.environ.get("LC_TIME")
        os.environ["LC_TIME"] = "ar_EG.UTF-8"
        try:
            self.assertEqual(qt_texts.ensure_date_locale(), "ar_EG.UTF-8")
        finally:
            if was is None:
                os.environ.pop("LC_TIME", None)
            else:
                os.environ["LC_TIME"] = was

    def test_the_locale_is_set_before_the_application_is_built(self):
        source = Path(hub_module.__file__).read_text(encoding="utf-8")
        start = source.index("def main(")
        body = source[start:start + 700]
        self.assertIn("ensure_date_locale()", body)
        self.assertLess(body.index("ensure_date_locale()"), body.index("QApplication("))

    def test_the_choose_button_returns_the_folder_it_shows(self):
        import tempfile
        base = Path(tempfile.mkdtemp())
        (base / "beta").mkdir()
        dialog = qt_texts.file_dialog(None, "اختيار فولدر", str(base), language="ar")

        def press_choose():
            box = dialog.findChild(QDialogButtonBox)
            if box is None:
                raise AssertionError("the dialog lost its buttons")
            accepted = [b for b in box.buttons()
                        if box.buttonRole(b) == QDialogButtonBox.ButtonRole.AcceptRole]
            if len(accepted) != 1:
                raise AssertionError("the dialog lost its choose button")
            accepted[0].click()

        QTimer.singleShot(400, press_choose)
        self.assertEqual(dialog.exec(), QFileDialog.DialogCode.Accepted.value)
        self.assertEqual(dialog.selectedFiles(), [str(base)])


class TheDialogWearsALightThemeToo(unittest.TestCase):
    """The glass sheet is written for a dark window: its words are white.

    On the light theme that made the filter box read as an empty rectangle - white words
    on cream, only the arrow visible. These tests count the ink in that box, so a theme
    whose words disappear fails here instead of in a screenshot nobody zoomed.
    """

    def _filter_box_ink(self, theme_id):
        import preferences
        path = Path(preferences.config_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"interface_language": "ar", "theme": theme_id}), encoding="utf-8")
        dialog = qt_texts.file_dialog(None, "اختيار فولدر", "/tmp", language="ar")
        dialog.resize(760, 500)
        dialog.show()
        for _ in range(30):
            app.processEvents()
            time.sleep(0.01)
        boxes = dialog.findChildren(QComboBox)
        self.assertTrue(boxes, "the dialog has no filter box")
        shot = boxes[-1].grab().toImage()
        dark = light = 0
        for y in range(0, shot.height(), 2):
            for x in range(0, shot.width(), 2):
                colour = shot.pixelColor(x, y)
                luma = (colour.red() * 299 + colour.green() * 587 + colour.blue() * 114) // 1000
                if luma < 100:
                    dark += 1
                elif luma > 200:
                    light += 1
        dialog.close()
        return dark, light

    def setUp(self):
        # the preferences file is shared with every other test in the tree, so whatever
        # was there before this class runs is put back exactly as it was
        import preferences
        self._path = Path(preferences.config_path())
        self._was = self._path.read_bytes() if self._path.exists() else None

    def tearDown(self):
        if self._was is None:
            self._path.unlink(missing_ok=True)
        else:
            self._path.write_bytes(self._was)

    def test_a_light_theme_writes_dark_words(self):
        dark, light = self._filter_box_ink("paper")
        self.assertGreater(dark, 20, "the filter box has no dark ink: white words on cream")

    def test_a_dark_theme_still_writes_light_words(self):
        dark, light = self._filter_box_ink("aurora")
        self.assertGreater(light, 20, "the dark dialog lost its light words")

    def test_the_light_sheet_is_only_for_a_light_theme(self):
        self.assertTrue(qt_texts._is_light("#f4f1e8"))
        self.assertFalse(qt_texts._is_light("#19233f"))


if __name__ == "__main__":
    unittest.main()
