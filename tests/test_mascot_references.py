"""Importing a reference image must be safe: no silent overwrite, no odd files.

The reference sheet is the user's own artwork, so the rules matter more than
the feature: an import that replaces something without asking loses work.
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
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import mascot_references  # noqa: E402
from mascot_catalog import MascotSelection  # noqa: E402

app = QApplication.instance() or QApplication([])


def write_png(path, size=32, colour="#3366cc"):
    image = QImage(size, size, QImage.Format.Format_RGB32)
    image.fill(QColor(colour))
    path.parent.mkdir(parents=True, exist_ok=True)
    assert image.save(str(path), "PNG")
    return path


class ReferenceImportTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.root = Path(self._dir.name) / "references"
        self.selection = MascotSelection("white_cat", "coding")

    def test_the_first_import_lands_where_the_studio_looks(self):
        source = write_png(Path(self._dir.name) / "sheet.png")
        target = mascot_references.import_reference(self.selection, source, root=self.root)
        self.assertTrue(target.is_file())
        self.assertEqual(target, mascot_references.reference_path(self.selection, self.root))
        self.assertIn("white_cat", str(target))
        self.assertTrue(target.name.startswith("coding"))

    def test_a_second_import_never_overwrites_without_being_asked(self):
        first = write_png(Path(self._dir.name) / "one.png", colour="#112233")
        second = write_png(Path(self._dir.name) / "two.png", colour="#ff0000")
        target = mascot_references.import_reference(self.selection, first, root=self.root)
        before = target.read_bytes()
        with self.assertRaises(OSError):
            mascot_references.import_reference(self.selection, second, root=self.root)
        self.assertEqual(target.read_bytes(), before)

    def test_an_explicit_replacement_replaces_it(self):
        first = write_png(Path(self._dir.name) / "one.png", colour="#112233")
        second = write_png(Path(self._dir.name) / "two.png", colour="#ff0000")
        target = mascot_references.import_reference(self.selection, first, root=self.root)
        before = target.read_bytes()
        mascot_references.import_reference(self.selection, second, root=self.root, replace=True)
        self.assertNotEqual(target.read_bytes(), before)

    def test_a_missing_or_odd_source_is_refused(self):
        directory = Path(self._dir.name) / "folder"
        directory.mkdir()
        text = Path(self._dir.name) / "notes.png"
        text.write_text("not an image")
        for source in (Path(self._dir.name) / "missing.png", directory, text):
            with self.subTest(source=str(source)):
                with self.assertRaises((ValueError, OSError)):
                    mascot_references.import_reference(self.selection, source, root=self.root)
        self.assertFalse(mascot_references.reference_path(self.selection, self.root).exists())

    def test_a_jpeg_is_accepted_and_stored_as_png(self):
        source = Path(self._dir.name) / "sheet.jpg"
        image = QImage(40, 40, QImage.Format.Format_RGB32)
        image.fill(QColor("#224466"))
        self.assertTrue(image.save(str(source), "JPEG"))
        target = mascot_references.import_reference(self.selection, source, root=self.root)
        self.assertEqual(target.suffix, ".png")
        self.assertTrue(target.is_file())

    def test_the_selection_must_be_real(self):
        source = write_png(Path(self._dir.name) / "sheet.png")
        for bad in ("cat", None, 42):
            with self.assertRaises(ValueError):
                mascot_references.import_reference(bad, source, root=self.root)

    def test_no_temporary_file_is_left_behind(self):
        source = write_png(Path(self._dir.name) / "sheet.png")
        mascot_references.import_reference(self.selection, source, root=self.root)
        leftovers = [p.name for p in self.root.rglob(".reference-*")]
        self.assertEqual(leftovers, [])


if __name__ == "__main__":
    unittest.main()
