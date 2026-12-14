import ast
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class HubTests(unittest.TestCase):
    def test_app_entry(self):
        entry=(ROOT/"config/includes.chroot/usr/share/applications/abo-rawya-hub.desktop").read_text()
        self.assertIn("Exec=/usr/bin/python3 /usr/lib/abo-rawya/hub.py",entry)
        ast.parse((ROOT/"config/includes.chroot/usr/lib/abo-rawya/hub.py").read_text())
    def test_qt_dependency(self):
        self.assertIn("python3-pyqt6",(ROOT/"config/package-lists/rawya.list.chroot").read_text().splitlines())
    def test_component_files_exist(self):
        folder=ROOT/"config/includes.chroot/usr/lib/abo-rawya"
        for name in ("bubble.py","mascot.py","playground.py","reader_window.py","trash_window.py","settings.py","runtime_window.py"):
            with self.subTest(component=name):
                self.assertTrue((folder/name).is_file())
                ast.parse((folder/name).read_text())
