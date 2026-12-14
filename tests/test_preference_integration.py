import ast,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"
class Integration(unittest.TestCase):
    def test_mascot(self):
        s=(ROOT/"mascot.py").read_text();ast.parse(s)
        for key in ("mascot_enabled","mascot_size","mascot_speed","reduced_motion","save(prefs)"):self.assertIn(key,s)
    def test_bubble(self):
        s=(ROOT/"bubble.py").read_text();ast.parse(s);self.assertIn("bubble_enabled",s)
