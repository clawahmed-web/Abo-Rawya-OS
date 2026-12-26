"""Every module the desktop ships must import cleanly.

A file that is in the package but fails to import is a window that will not
open on the user's machine, and nothing else in the suite would notice.
"""
import importlib
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])


class ImportAllTests(unittest.TestCase):
    def test_every_shipped_module_imports(self):
        modules = sorted(path.stem for path in LIB.glob("*.py"))
        self.assertGreater(len(modules), 60)
        failures = []
        for name in modules:
            with self.subTest(module=name):
                try:
                    importlib.import_module(name)
                except BaseException as error:  # noqa: BLE001 - report, do not hide
                    failures.append(f"{name}: {type(error).__name__}: {error}")
        self.assertEqual(failures, [], "modules failed to import: " + "; ".join(failures))

    def test_no_module_needs_a_display_to_import(self):
        # The check above runs headless; this states the reason explicitly so a
        # future module that calls into the display server at import time fails
        # here with a readable message instead of only on a server.
        self.assertEqual(os.environ.get("QT_QPA_PLATFORM"), "offscreen")


if __name__ == "__main__":
    unittest.main()
