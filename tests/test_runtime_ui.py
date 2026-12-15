import ast,unittest
from pathlib import Path
class RuntimeUI(unittest.TestCase):
    def test_inspection_and_consent(self):
        code=(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya/runtime_window.py").read_text();ast.parse(code)
        self.assertIn("report=inspect(path)",code)
        self.assertIn("QMessageBox.question",code)
        self.assertIn("args=list(p.args)",code)
        self.assertIn("setArguments(args)",code)
        self.assertIn("stage_exe(selected,approved_identity)",code)
        self.assertIn("args=[str(staged)]",code)
        self.assertIn("WINEPREFIX",code)
        self.assertNotIn("shell=True",code)
