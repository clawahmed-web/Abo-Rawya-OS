import ast,unittest
from pathlib import Path
class DropTests(unittest.TestCase):
    def test_drop_requires_action(self):
        s=(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya/mascot.py").read_text()
        ast.parse(s)
        for marker in ("isLocalFile()", "Read locally", "Move to reversible trash", "StandardButton.Cancel", "window.feed(path)", "window.open_path(path)"):
            self.assertIn(marker,s)
