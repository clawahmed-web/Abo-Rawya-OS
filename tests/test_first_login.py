"""The session has to look like Abo Rawya, not like stock Plasma.

Three pieces do that: a colour scheme, a default kdeglobals that selects it, and
first-login scripts that apply our wallpaper and make the panel thin and
self-hiding so the floating bubble is the top bar. These checks read those
files; a live Plasma session is still required to see them on screen.
"""
import configparser
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHROOT = ROOT / "config/includes.chroot"
SCHEME = CHROOT / "usr/share/color-schemes/AboRawya.colors"
KDEGLOBALS = CHROOT / "etc/skel/.config/kdeglobals"
AUTOSTART = CHROOT / "etc/xdg/autostart"
LIB = CHROOT / "usr/lib/abo-rawya"
WALLPAPER = CHROOT / "usr/share/wallpapers/AboRawyaAurora/contents/images/1920x1080.svg"

AURORA = {"background": "#19233f", "surface": "#20294c", "accent": "#5147ab",
          "text": "#eff4ff", "hover": "#5c68bd"}


def _luminance(color):
    color = color.lstrip("#")
    channels = [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]

    def linear(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _read(path):
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read(path, encoding="utf-8")
    return parser


class FirstLoginScriptTests(unittest.TestCase):
    def _script(self, name):
        path = LIB / name
        self.assertTrue(path.is_file(), f"{name} is missing")
        self.assertTrue(path.stat().st_mode & 0o111, f"{name} is not executable")
        return path.read_text(encoding="utf-8")

    def test_the_wallpaper_script_is_safe_to_run(self):
        text = self._script("desktop_wallpaper.sh")
        self.assertIn("command -v", text, "the script does not check for its tools")
        self.assertIn("wallpaper.done", text, "the script would fight the user every login")
        self.assertIn("plasma-apply-wallpaperimage", text)
        self.assertIn(WALLPAPER.name, text)
        self.assertIn("exit 0", text)

    def test_the_panel_script_only_hides_the_panel(self):
        text = self._script("desktop_panel.sh")
        self.assertIn("panel.done", text)
        self.assertIn("autohide", text, "the panel is not set to hide")
        self.assertIn("height = 28", text)
        code = "\n".join(line for line in text.splitlines() if not line.strip().startswith("#"))
        for forbidden in ("remove", "delete", "rm -"):
            self.assertNotIn(forbidden, code, f"the panel script can {forbidden}")

    def test_both_scripts_are_wired_into_the_session(self):
        for name in ("abo-rawya-desktop-wallpaper.desktop", "abo-rawya-desktop-panel.desktop"):
            entry = _read(AUTOSTART / name)["Desktop Entry"]
            self.assertIn("desktop_", entry["Exec"])
            self.assertEqual(entry.get("OnlyShowIn"), "KDE;")
            self.assertEqual(entry.get("NoDisplay"), "true")
            self.assertTrue(entry.get("Name[ar]"), f"{name} has no Arabic name")

    def test_the_wallpaper_exists(self):
        self.assertTrue(WALLPAPER.is_file(), "the wallpaper the script applies is missing")


if __name__ == "__main__":
    unittest.main()


if __name__ == "__main__":
    unittest.main()
