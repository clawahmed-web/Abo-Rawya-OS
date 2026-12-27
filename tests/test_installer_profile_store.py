import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from installer_profile_document import build_document
from installer_profile_store import document_path, load_document, save_document


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = self.temp.name

    def test_round_trip(self):
        document = build_document("Ahmed laptop", ["office", "development"], language="ar", created_at=1765000000)
        path = save_document(self.root, document)
        self.assertEqual(os.path.dirname(path), os.path.realpath(self.root))
        self.assertEqual(load_document(self.root), document)

    def test_missing_document_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            load_document(self.root)

    def test_second_save_replaces_the_first(self):
        save_document(self.root, build_document("First", ["office"]))
        save_document(self.root, build_document("Second", ["gaming"]))
        loaded = load_document(self.root)
        self.assertEqual(loaded["name"], "Second")
        self.assertEqual(loaded["selection"], ["gaming"])

    def test_no_temporary_files_are_left_behind(self):
        save_document(self.root, build_document("Clean", ["office"]))
        leftovers = [name for name in os.listdir(self.root) if name.startswith(".installer-profile-")]
        self.assertEqual(leftovers, [])

    def test_missing_root_is_refused(self):
        with self.assertRaises(ValueError):
            save_document(os.path.join(self.root, "absent"), build_document("x", []))

    def test_symlinked_root_is_refused(self):
        real = Path(self.root) / "real"
        real.mkdir()
        link = Path(self.root) / "link"
        os.symlink(real, link)
        with self.assertRaises(ValueError):
            save_document(str(link), build_document("x", []))
        with self.assertRaises(ValueError):
            load_document(str(link))

    def test_symlinked_document_is_refused(self):
        elsewhere = Path(self.root) / "elsewhere.json"
        elsewhere.write_text("{}", encoding="utf-8")
        target = Path(document_path(self.root))
        os.symlink(elsewhere, target)
        with self.assertRaises(ValueError):
            save_document(self.root, build_document("x", []))
        with self.assertRaises(ValueError):
            load_document(self.root)

    def test_invalid_document_is_refused_before_writing(self):
        with self.assertRaises(ValueError):
            save_document(self.root, {"schema_version": 7})
        self.assertEqual(os.listdir(self.root), [])

    def test_bad_paths_are_refused(self):
        with self.assertRaises(ValueError):
            save_document("", build_document("x", []))
        with self.assertRaises(ValueError):
            save_document("bad\x00path", build_document("x", []))


if __name__ == "__main__":
    unittest.main()
