"""Replacing a theme must keep the old one.

The owner's rule is that nothing is deleted on an update and old versions go to
`old`. Replacing a saved theme used to overwrite the file in place.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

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

    def test_built_in_themes_are_never_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                theme_store.install_theme(AURORA, directory=directory, replace=True)


if __name__ == "__main__":
    unittest.main()
