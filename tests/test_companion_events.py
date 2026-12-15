import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from companion_events import Activity,Reaction,decide
class EventTests(unittest.TestCase):
    def test_priority_and_motion(self):
        self.assertEqual(decide(Activity(private=True,gaming=True,video=True,music=True)),Reaction("incognito","rest",False))
        self.assertEqual(decide(Activity(gaming=True,music=True)).mode,"gaming")
        self.assertEqual(decide(Activity(video=True,music=True)).action,"sit")
        self.assertEqual(decide(Activity(music=True)).action,"dance")
        self.assertFalse(decide(Activity(music=True,reduced_motion=True)).animated)
        self.assertFalse(decide(Activity(paused=True,video=True)).animated)
        for activity in (Activity(private=True),Activity(video=True),Activity(music=True),Activity()):
            self.assertFalse(decide(activity).read_content)
