import ast,unittest
from pathlib import Path
class SettingsTests(unittest.TestCase):
    def test_controls(self):
        root=Path(__file__).resolve().parents[1]/"config/includes.chroot"
        s=(root/"usr/lib/abo-rawya/settings.py").read_text();ast.parse(s)
        for k in ("setRange(48,180)","setRange(.2,2)","save(p)","fill(DEFAULTS)"):self.assertIn(k,s)
        self.assertIn("settings.py",(root/"usr/share/applications/abo-rawya-settings.desktop").read_text())
