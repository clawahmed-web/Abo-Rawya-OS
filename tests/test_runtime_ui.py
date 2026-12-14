import ast,unittest
from pathlib import Path
class RuntimeUI(unittest.TestCase):
    def test_inspection(self):
        root=Path(__file__).resolve().parents[1]/"config/includes.chroot"
        code=(root/"usr/lib/abo-rawya/runtime_window.py").read_text();ast.parse(code)
        self.assertIn("report=inspect(path)",code)
        self.assertNotIn("QProcess.start",code)
