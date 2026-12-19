import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"config/includes.chroot/usr/lib/abo-rawya"))
from bubble_layout import bubble_width, bubble_position

class BubbleLayoutTests(unittest.TestCase):
    def test_compact_width_is_dynamic_island_sized(self):
        self.assertEqual(bubble_width(False),300)
        self.assertLess(bubble_width(False),400)

    def test_expanded_width_is_wider_than_compact(self):
        self.assertEqual(bubble_width(True),560)
        self.assertGreater(bubble_width(True),bubble_width(False))

    def test_position_centers_on_wide_screen(self):
        self.assertEqual(bubble_position(0,0,1920,300,54,8),(810,8))

    def test_position_clamps_to_narrow_screen(self):
        self.assertEqual(bubble_position(0,0,240,300,54,8),(0,8))

    def test_position_respects_screen_origin(self):
        self.assertEqual(bubble_position(100,40,1200,300,54,12),(550,52))

if __name__=="__main__":unittest.main()
