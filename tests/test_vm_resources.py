import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_resources import Plan,recommend,validate
class ResourceTests(unittest.TestCase):
    def test_owner_scale_and_minimum(self):
        self.assertEqual(recommend(16384,8,100),Plan(8192,4,68))
        self.assertEqual(validate(recommend(8192,4,96),8192,4,96),Plan(4096,2,64))
        for args in ((4096,8,100),(16384,2,100),(16384,8,95),(True,8,100)):
            with self.assertRaises(ValueError):recommend(*args)
        for plan in (Plan(12288,4,68),Plan(8192,8,68),Plan(8192,4,100),Plan(True,4,68)):
            with self.assertRaises(ValueError):validate(plan,16384,8,100)
