import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from depth_pose import *
class FeatureTests(unittest.TestCase):
    def test_lift_and_bounds(self):
        self.assertEqual(depth_pose(1,0,False),(1,0,0))
        self.assertEqual(depth_pose(1,0,True,True),(1,0,0))
        self.assertEqual(depth_pose(10,-10,True),(1.12,2,-4.5))
        with self.assertRaises(ValueError):depth_pose(float("nan"),0,True)
