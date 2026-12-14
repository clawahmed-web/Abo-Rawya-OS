import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from rest import Rest
class RestTests(unittest.TestCase):
    def test_idle_then_motion(self):
        r=Rest(threshold=2)
        self.assertFalse(r.update(1,(0,0)))
        self.assertTrue(r.update(1,(0,0)))
        self.assertFalse(r.update(.1,(1,0)))
        self.assertEqual(r.idle,0)
    def test_busy_and_opt_out(self):
        r=Rest(threshold=1)
        r.sleep();self.assertFalse(r.update(.1,(0,0),busy=True))
        r.sleep();self.assertFalse(r.update(.1,(0,0),enabled=False))
        with self.assertRaises(ValueError):r.update(-1,(0,0))
