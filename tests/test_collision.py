import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from collision import Icon,CollisionTracker
class CollisionTests(unittest.TestCase):
    def test_entry_once_and_reentry(self):
        tracker=CollisionTracker(); icons=[Icon("Files",10,10)]
        self.assertEqual(tracker.update(0,0,20,icons),{"Files"})
        self.assertEqual(tracker.update(0,0,20,icons),set())
        self.assertEqual(tracker.update(200,0,20,icons),set())
        self.assertEqual(tracker.update(10,10,20,icons),{"Files"})
    def test_no_edge_collision(self):
        self.assertEqual(CollisionTracker().update(0,0,10,[Icon("A",10,10)]),set())
