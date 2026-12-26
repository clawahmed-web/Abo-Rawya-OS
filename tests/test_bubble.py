import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "config/includes.chroot"


class IslandTests(unittest.TestCase):
    def setUp(self):
        self.code = (ROOT / "usr/lib/abo-rawya/bubble.py").read_text(encoding="utf-8")

    def test_the_companion_starts_the_island(self):
        self.assertTrue((ROOT / "etc/xdg/autostart/abo-rawya-mascot.desktop").is_file())
        self.assertFalse((ROOT / "etc/xdg/autostart/abo-rawya-bubble.desktop").exists(),
                         "the island belongs to the companion; a second copy would float over it")

    def test_module_parses(self):
        ast.parse(self.code)

    def test_island_keeps_its_contract(self):
        for marker in ("QDateTime.currentDateTime()", "WindowStaysOnTopHint", "RAWYA",
                       "island_rect_state(", "mascot_pixmap(", "island_state("):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.code)

    def test_island_is_glass_and_asks_for_blur(self):
        self.assertIn("WA_TranslucentBackground", self.code)
        self.assertIn("_KDE_NET_WM_BLUR_BEHIND_REGION", self.code)
        self.assertIn("GLASS_ALPHA", self.code)

    def test_maximized_window_detection_is_guarded(self):
        # A missing KWin answer must leave the island as it was, not hide it.
        self.assertIn("gdbus", self.code)
        self.assertIn("if not process.waitForFinished(1500)", self.code)

    def test_home_controls_live_in_the_island(self):
        for marker in ("feed_button", "refill_button", "hunger", "refresh_home"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.code)


if __name__ == "__main__":
    unittest.main()
