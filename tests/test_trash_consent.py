"""The trash asks through the policy, and only promises a bin that can take the file."""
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
    from PyQt6.QtWidgets import QApplication, QMessageBox
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import drop_consent  # noqa: E402
import preview_confirm  # noqa: E402
import trash_window  # noqa: E402

app = QApplication.instance() or QApplication([])
YES = QMessageBox.StandardButton.Yes
NO = QMessageBox.StandardButton.No


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.previous_data = os.environ.get("XDG_DATA_HOME")
        os.environ["XDG_DATA_HOME"] = str(self.root / "data")
        self.addCleanup(self._restore_data)
        self.window = trash_window.TrashWindow()
        self.addCleanup(self.window.close)
        self.document = self.root / "notes.txt"
        self.document.write_text("hello", encoding="utf-8")

    def _restore_data(self):
        if self.previous_data is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = self.previous_data

    def test_saying_no_moves_nothing(self):
        with patch.object(QMessageBox, "question", return_value=NO):
            self.assertFalse(self.window.feed(self.document))
        self.assertTrue(self.document.exists())
        self.assertEqual(self.window.trash.entries(), [])

    def test_the_question_carries_the_recoverable_window(self):
        with patch.object(QMessageBox, "question", return_value=NO) as asked:
            self.window.feed(self.document)
        self.assertIn(str(drop_consent.TRASH_DAYS), asked.call_args[0][2])

    def test_saying_yes_moves_the_file_to_the_bin(self):
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertTrue(self.window.feed(self.document))
        self.assertFalse(self.document.exists())
        self.assertEqual(len(self.window.trash.entries()), 1)
        self.assertEqual(self.window.items.count(), 1)

    def test_a_directory_is_refused_before_anything_is_moved(self):
        folder = self.root / "folder"
        folder.mkdir()
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertFalse(self.window.feed(folder))
        self.assertTrue(folder.is_dir())
        self.assertEqual(self.window.trash.entries(), [])
        self.assertIn(preview_confirm.UNSAFE_KIND, self.window.message.text())

    def test_a_symlink_is_refused_before_anything_is_moved(self):
        link = self.root / "link.txt"
        link.symlink_to(self.document)
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertFalse(self.window.feed(link))
        self.assertTrue(link.is_symlink())
        self.assertTrue(self.document.exists())
        self.assertEqual(self.window.trash.entries(), [])

    def test_a_missing_file_is_refused(self):
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertFalse(self.window.feed(self.root / "gone.txt"))
        self.assertIn(preview_confirm.MISSING.format(self.root / "gone.txt"), self.window.message.text())

    def test_the_same_file_is_not_offered_twice(self):
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertTrue(self.window.feed(self.document))
        stored = self.window.trash.entries()[0][1]
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertFalse(self.window.feed(stored))
        self.assertEqual(len(self.window.trash.entries()), 1)


if __name__ == "__main__":
    unittest.main()
