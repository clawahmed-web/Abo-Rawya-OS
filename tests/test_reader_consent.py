"""The reader looks at the file first, asks, and then goes through the policy."""
import os
import sys
import tempfile
import time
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

import preview_confirm  # noqa: E402
import reader_window  # noqa: E402

app = QApplication.instance() or QApplication([])
YES = QMessageBox.StandardButton.Yes
NO = QMessageBox.StandardButton.No


class FactsTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def test_a_regular_file_is_a_file_with_a_size_and_a_date(self):
        target = self.root / "notes.txt"
        target.write_text("hello", encoding="utf-8")
        facts = reader_window.file_facts(target)
        self.assertEqual(facts["kind"], "file")
        self.assertEqual(facts["size"], 5)
        self.assertEqual(len(facts["changed"]), 10)

    def test_a_directory_is_not_a_file(self):
        self.assertEqual(reader_window.file_facts(self.root)["kind"], "directory")

    def test_a_symlink_is_seen_as_a_symlink_and_not_followed(self):
        target = self.root / "notes.txt"
        target.write_text("hello", encoding="utf-8")
        link = self.root / "link.txt"
        link.symlink_to(target)
        self.assertEqual(reader_window.file_facts(link)["kind"], "symlink")

    def test_a_missing_file_is_named_missing(self):
        self.assertEqual(reader_window.file_facts(self.root / "gone.txt")["kind"], "missing")

    def test_the_preview_line_carries_no_contents(self):
        target = self.root / "notes.txt"
        target.write_text("secret words", encoding="utf-8")
        line = reader_window.preview_line(reader_window.file_facts(target))
        self.assertIn("notes.txt", line)
        self.assertIn("never reads the contents", line)
        self.assertNotIn("secret words", line)

    def test_a_file_without_a_size_gets_no_line(self):
        self.assertEqual(reader_window.preview_line({"path": "/tmp/x", "kind": "missing"}), "")


class OpenTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.document = self.root / "notes.txt"
        self.document.write_text("مرحبا Abshdy", encoding="utf-8")
        self.window = reader_window.ReaderWindow()
        self.addCleanup(self.window.close)

    def test_saying_no_reads_nothing(self):
        with patch.object(QMessageBox, "question", return_value=NO) as asked:
            self.assertFalse(self.window.open_path(self.document))
        self.assertEqual(asked.call_args[0][2].split("\n")[0],
                         "Allow Abshdy to read this document locally?")
        self.assertEqual(self.window.text.toPlainText(), "")

    def test_the_question_carries_the_metadata_line(self):
        with patch.object(QMessageBox, "question", return_value=NO) as asked:
            self.window.open_path(self.document)
        self.assertIn("notes.txt", asked.call_args[0][2])
        self.assertIn("bytes", asked.call_args[0][2])

    def test_saying_yes_reads_the_document(self):
        with patch.object(QMessageBox, "question", return_value=YES):
            self.assertTrue(self.window.open_path(self.document))
        self.assertEqual(self.window.text.toPlainText(), "مرحبا Abshdy")

    def test_a_symlink_is_refused_even_after_a_yes(self):
        link = self.root / "link.txt"
        link.symlink_to(self.document)
        with patch.object(QMessageBox, "question", return_value=YES), \
                patch.object(QMessageBox, "warning") as warned:
            self.assertFalse(self.window.open_path(link))
        self.assertTrue(warned.called)
        self.assertEqual(self.window.text.toPlainText(), "")

    def test_a_directory_is_refused_even_after_a_yes(self):
        with patch.object(QMessageBox, "question", return_value=YES), \
                patch.object(QMessageBox, "warning") as warned:
            self.assertFalse(self.window.open_path(self.root))
        self.assertTrue(warned.called)

    def test_a_missing_file_is_refused_even_after_a_yes(self):
        with patch.object(QMessageBox, "question", return_value=YES), \
                patch.object(QMessageBox, "warning") as warned:
            self.assertFalse(self.window.open_path(self.root / "gone.txt"))
        self.assertTrue(warned.called)

    def test_the_refusal_comes_from_the_policy(self):
        with patch.object(QMessageBox, "question", return_value=YES), \
                patch.object(QMessageBox, "warning") as warned:
            self.window.open_path(self.root / "gone.txt")
        self.assertEqual(warned.call_args[0][2], preview_confirm.MISSING.format(self.root / "gone.txt"))


if __name__ == "__main__":
    unittest.main()
