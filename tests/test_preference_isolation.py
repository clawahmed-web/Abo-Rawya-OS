import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from preferences import load,validate,DEFAULTS
class IsolationTests(unittest.TestCase):
    def test_defaults_are_independent(self):
        a=validate(None);b=validate(None)
        a["favorites"].clear();a["behavior"]["idle_seconds"]=999
        self.assertEqual(b,DEFAULTS)
        self.assertTrue(b["favorites"])
        self.assertNotEqual(a["behavior"],b["behavior"])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"prefs.json"
            p.write_bytes(b"\xff")
            c=load(p);c["favorites"].clear()
            self.assertEqual(load(p),b)
            p.unlink();c=load(p);c["behavior"]["idle_seconds"]=777
            self.assertEqual(load(p),b)
