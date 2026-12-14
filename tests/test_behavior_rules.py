import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from behavior_rules import Behavior
from preferences import validate
class BehaviorTests(unittest.TestCase):
    def test_round_trip_and_rejection(self):
        b=Behavior(30,"chase",False)
        self.assertEqual(Behavior.from_dict(b.as_dict()),b)
        self.assertEqual(validate({"behavior":b.as_dict()})["behavior"],b.as_dict())
        for data in ({"idle_seconds":1,"play_mode":"chase","idle_animation":True},{"idle_seconds":30,"play_mode":"exec","idle_animation":True},{"idle_seconds":30,"play_mode":"off","idle_animation":True,"code":"anything"}):
            with self.assertRaises(ValueError):Behavior.from_dict(data)
