import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from media_status import parse_status
class MediaStatusTests(unittest.TestCase):
    def test_status_only(self):
        self.assertTrue(parse_status("Paused\nPlaying\n"))
        for s in ("","Stopped","Paused","NotPlaying","playing","title: Playing"):
            self.assertFalse(parse_status(s))
