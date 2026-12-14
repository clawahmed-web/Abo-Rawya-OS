import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from proximity import Proximity
class ProximityTests(unittest.TestCase):
    def test_hysteresis(self):
        p=Proximity()
        self.assertFalse(p.update(0,0,140,0,96))
        self.assertTrue(p.update(0,0,100,0,96))
        self.assertEqual((p.dx,p.dy),(1.0,0.0))
        self.assertTrue(p.update(0,0,140,0,96))
        self.assertFalse(p.update(0,0,180,0,96))
        self.assertEqual((p.dx,p.dy),(0,0))
    def test_disabled_invalid_and_center(self):
        p=Proximity()
        self.assertTrue(p.update(0,0,0,0,96))
        self.assertEqual((p.dx,p.dy),(0,0))
        self.assertFalse(p.update(0,0,0,0,96,False))
        self.assertFalse(p.update(0,0,float("nan"),0,96))
        self.assertFalse(p.update(0,0,0,0,0))
