import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from media_motion import dance_pose
from signature_motion import Pose,PROFILES
class MediaMotionTests(unittest.TestCase):
    def test_distinct_dances_and_bounds(self):
        poses={dance_pose(s,.37) for s in PROFILES}
        self.assertEqual(len(poses),len(PROFILES))
        for s in PROFILES:
            self.assertEqual(dance_pose(s,2,True),Pose())
            for i in range(100):
                p=dance_pose(s,i/10)
                self.assertLessEqual(abs(p.angle),12)
                self.assertLessEqual(p.lift,8)
                self.assertGreater(p.scale_y,.9)
        self.assertEqual(dance_pose("unknown",1),Pose())
        self.assertEqual(dance_pose("wolf",float("nan")),Pose())
