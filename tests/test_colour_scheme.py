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


class ColourSchemeTests(unittest.TestCase):
    def test_the_scheme_is_complete_and_matches_aurora(self):
        scheme = _read(SCHEME)
        for group in ("General", "Colors:Window", "Colors:View", "Colors:Button",
                      "Colors:Selection", "Colors:Tooltip", "Colors:Header", "WM"):
            self.assertIn(group, scheme, f"{group} missing from the scheme")
        self.assertEqual(scheme["General"]["ColorScheme"], "AboRawya")
        self.assertEqual(scheme["Colors:Window"]["BackgroundNormal"].lower(), AURORA["background"])
        self.assertEqual(scheme["Colors:Window"]["ForegroundNormal"].lower(), AURORA["text"])
        self.assertEqual(scheme["Colors:Selection"]["BackgroundNormal"].lower(), AURORA["accent"])

    def test_text_stays_readable_on_every_surface(self):
        scheme = _read(SCHEME)
        for group in ("Colors:Window", "Colors:View", "Colors:Button", "Colors:Tooltip"):
            with self.subTest(group=group):
                background = scheme[group]["BackgroundNormal"]
                self.assertGreaterEqual(_contrast(scheme[group]["ForegroundNormal"], background), 4.5,
                                        f"{group} text on {background} is too faint")
        selection = scheme["Colors:Selection"]
        self.assertGreaterEqual(_contrast(selection["ForegroundNormal"],
                                          selection["BackgroundNormal"]), 4.5)

    def test_the_default_profile_selects_our_scheme(self):
        self.assertEqual(_read(KDEGLOBALS)["General"]["ColorScheme"], "AboRawya")


if __name__ == "__main__":
    unittest.main()
