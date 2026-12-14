import ast,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot"
class TrashUI(unittest.TestCase):
    def test_confirmation_and_restore(self):
        s=(ROOT/"usr/lib/abo-rawya/trash_window.py").read_text()
        ast.parse(s)
        self.assertIn("QMessageBox.question",s)
        self.assertIn("self.trash.move(path)",s)
        self.assertIn("self.trash.restore",s)
