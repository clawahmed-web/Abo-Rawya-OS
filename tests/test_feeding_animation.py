import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from feeding_animation import sample,DURATION
class FeedingAnimationTests(unittest.TestCase):
    def test_phases_and_food_disappearance(self):
        poses=[sample(t) for t in (.1,.9,1.6,2.3,3.4)]
        self.assertEqual([p.phase for p in poses],["reach","open","swallow","chew","settle"])
        self.assertGreater(poses[1].mouth,poses[0].mouth)
        self.assertLess(poses[2].food_size,poses[1].food_size)
        self.assertEqual(poses[3].food_size,0)
        self.assertGreater(poses[1].paws,0)
        self.assertAlmostEqual(sample(DURATION).sx,1)
    def test_reduced_motion_and_clamping(self):
        self.assertEqual(sample(0,True),sample(3,True))
        self.assertEqual(sample(-1),sample(0))
        self.assertEqual(sample(10),sample(DURATION))
        with self.assertRaises(ValueError):sample(float("nan"))
