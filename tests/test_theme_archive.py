"""Replacing a theme must keep the old one.

The owner's rule is that nothing is deleted on an update and old versions go to
`old`. Replacing a saved theme used to overwrite the file in place.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import theme_store  # noqa: E402
from themes import AURORA  # noqa: E402


class ThemeArchiveTests(unittest.TestCase):
    def test_replacing_keeps_the_previous_file_in_old(self):
        with tempfile.TemporaryDirectory() as directory:
            first = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": "First"})
            second = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": "Second"})
            path = theme_store.install_theme(first, directory=directory)
            self.assertEqual(theme_store.read_theme(path).name, "First")
            with self.assertRaises(FileExistsError):
                theme_store.install_theme(second, directory=directory)
            theme_store.install_theme(second, directory=directory, replace=True)
            self.assertEqual(theme_store.read_theme(path).name, "Second")
            archived = list((Path(directory) / "old").glob("mine-*.json"))
            self.assertEqual(len(archived), 1, "the previous version was not archived")
            self.assertEqual(theme_store.read_theme(archived[0]).name, "First")

    def test_two_replacements_keep_both_old_versions(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("One", "Two", "Three"):
                theme = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": name})
                theme_store.install_theme(theme, directory=directory, replace=True)
            archived = sorted((Path(directory) / "old").glob("mine-*.json"))
            self.assertEqual(len(archived), 2)
            names = sorted(theme_store.read_theme(p).name for p in archived)
            self.assertEqual(names, ["One", "Two"])

    def test_failed_replacement_keeps_previous_theme_active_and_archived(self):
        with tempfile.TemporaryDirectory() as directory:
            first = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": "First"})
            second = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": "Second"})
            path = theme_store.install_theme(first, directory=directory)
            before = path.read_bytes()
            with patch.object(theme_store, "write_theme", side_effect=OSError("disk write failed")):
                with self.assertRaisesRegex(OSError, "disk write failed"):
                    theme_store.install_theme(second, directory=directory, replace=True)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(theme_store.all_themes(directory)["mine"].name, "First")
            archived = list((Path(directory) / "old").glob("mine-*.json"))
            self.assertEqual(len(archived), 1)
            self.assertEqual(archived[0].read_bytes(), before)

    def test_archive_name_collision_preserves_existing_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old = root / "old"
            old.mkdir()
            occupied = old / "mine-20261226-011223.json"
            occupied.write_bytes(b"existing backup")
            first = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": "First"})
            second = theme_store.Theme(**{**AURORA.to_dict(), "id": "mine", "name": "Second"})
            path = theme_store.install_theme(first, directory=directory)
            with patch.object(theme_store.time, "strftime", return_value="20261226-011223"):
                theme_store.install_theme(second, directory=directory, replace=True)
            self.assertEqual(occupied.read_bytes(), b"existing backup")
            self.assertEqual(theme_store.read_theme(old / "mine-20261226-011223-1.json").name, "First")
            self.assertEqual(theme_store.read_theme(path).name, "Second")

    def test_built_in_themes_are_never_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                theme_store.install_theme(AURORA, directory=directory, replace=True)


if __name__ == "__main__":
    unittest.main()
