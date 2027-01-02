"""The backups page draws the real file, and says what the button really did."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import backup_view  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import backup_ui  # noqa: E402

app = QApplication.instance() or QApplication([])


class Box(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="abo-rawya-backup-ui-"))
        self.source = self.root / "config"
        self.source.mkdir()
        (self.source / "preferences.json").write_text('{"theme": "aurora"}', encoding="utf-8")
        self.target = self.root / "backups"

    def build(self, on_backup=None, language="en"):
        screen = backup_view.screen(self.target, language)
        return backup_ui.build(screen, on_backup=on_backup, language=language)

    def test_a_screen_is_needed(self):
        for bad in (None, [], "backups"):
            with self.assertRaises(ValueError):
                backup_ui.build(bad)

    def test_a_machine_with_no_backup_says_so_and_shows_where_they_go(self):
        page = self.build()
        self.assertEqual(page.rows, [])
        self.assertTrue(page.empty.isVisible() or page.empty.text())
        self.assertEqual(page.empty.text(), "No backup has been made on this machine yet.")
        self.assertIn(str(self.target), page.where.text())

    def test_a_real_backup_is_drawn_with_its_size_and_digest(self):
        made = backup_view.create(self.source, self.target, name="a.tar.gz")
        page = self.build()
        values = [row.value.text() for row in page.rows]
        self.assertIn("{} bytes".format(made["bytes"]), values)
        self.assertTrue(any(made["sha256"][:32] in value for value in values))
        self.assertEqual(page.empty.text(), "")

    def test_a_backup_that_no_longer_matches_is_not_drawn_as_a_quiet_note(self):
        made = backup_view.create(self.source, self.target, name="a.tar.gz")
        Path(made["path"]).unlink()
        page = self.build()
        self.assertEqual(page.verdict.objectName(), "Error")
        self.assertIn("not on disk", page.verdict.text())

    def test_the_button_makes_one_and_says_what_it_wrote(self):
        calls = []

        def make():
            calls.append(1)
            return backup_view.create(self.source, self.target, name="b.tar.gz")

        page = self.build(on_backup=make)
        page.button.click()
        self.assertEqual(len(calls), 1)
        self.assertIn("b.tar.gz", page.status.text())
        self.assertIn("bytes", page.status.text())

    def test_a_failed_write_is_said_out_loud(self):
        def make():
            raise OSError("No space left on device")

        page = self.build(on_backup=make)
        page.button.click()
        self.assertIn("No space left on device", page.status.text())

    def test_the_restore_button_does_nothing_until_the_box_is_ticked(self):
        import restore_view
        made = backup_view.create(self.source, self.target, name="a.tar.gz")
        live = self.root / "live"
        live.mkdir()
        (live / "notes.txt").write_text("changed", encoding="utf-8")
        calls = []
        page = self.build()
        page.update_restore(restore_view.screen(made["path"], live, "en"))
        page.on_restore = lambda plan, consent: calls.append(consent) or {"line": "ok"}
        page.run_restore()
        self.assertEqual(calls, [])
        self.assertTrue(page.restore_line.text())
        page.consent.setChecked(True)
        self.assertTrue(page.restore_button.isEnabled())
        page.run_restore()
        self.assertEqual(calls, [True])

    def test_the_page_speaks_arabic(self):
        backup_view.create(self.source, self.target, name="a.tar.gz")
        page = self.build(language="ar")
        self.assertEqual(page.title.text(), "النسخ الاحتياطي")
        self.assertEqual(page.button.text(), "اعمل نسخة دلوقتي")
        self.assertEqual(page.verdict.text(),
                         "الملف اللي على القرص لسه مطابق للسجل اللي اتكتب معاه.")


if __name__ == "__main__":
    unittest.main()
