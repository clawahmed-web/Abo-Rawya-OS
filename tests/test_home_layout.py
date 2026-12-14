import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from home_layout import home_rect
from preferences import validate
class HomeTests(unittest.TestCase):
    def test_half_screen_center(self):
        self.assertEqual(home_rect(0,0,1920,1080),(480,8,960,184))
    def test_offset_and_collapse(self):
        self.assertEqual(home_rect(-1920,30,1920,1080,.5,True),(-1440,38,960,48))
    def test_small_screen(self):
        self.assertEqual(home_rect(0,0,220,100),(0,0,220,100))
    def test_preferences(self):
        self.assertEqual(validate({"home_width":75})["home_width"],75)
        self.assertEqual(validate({"home_width":999})["home_width"],50)
