import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from idle_pose import *
class FeatureTests(unittest.TestCase):
    def test_breath_and_blink(self):
        self.assertNotEqual(idle_pose(0)[0],idle_pose(.7)[0])
        self.assertTrue(idle_pose(4.4)[1])
        self.assertFalse(idle_pose(1)[1])
        self.assertEqual(idle_pose(4.4,True),(1.0,False))
        self.assertTrue(idle_pose(0,True,True)[1])
