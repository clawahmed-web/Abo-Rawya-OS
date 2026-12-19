import ast
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot"
class BubbleTests(unittest.TestCase):
    def test_autostart(self):
        self.assertIn("OnlyShowIn=KDE;",(ROOT/"etc/xdg/autostart/abo-rawya-bubble.desktop").read_text())
        code=(ROOT/"usr/lib/abo-rawya/bubble.py").read_text()
        ast.parse(code)
        self.assertIn("QDateTime.currentDateTime()",code)
        self.assertIn("WindowStaysOnTopHint",code)
        self.assertIn("setFixedWidth(bubble_width(False))",code)
        self.assertIn("bubble_position(",code)
        self.assertIn("RAWYA",code)
