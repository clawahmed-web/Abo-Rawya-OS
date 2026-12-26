"""Verify the packaged Plasma palette and its new-profile defaults."""
import configparser
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHROOT = ROOT / "config/includes.chroot"
SCHEME = CHROOT / "usr/share/color-schemes/AboRawya.colors"
KDEGLOBALS = CHROOT / "etc/skel/.config/kdeglobals"



def _luminance(color):
    channels = [int(value) / 255 for value in color.split(",")]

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
        self.assertEqual(scheme["Colors:Window"]["BackgroundNormal"], "25,35,63")
        self.assertEqual(scheme["Colors:Window"]["ForegroundNormal"], "239,244,255")
        self.assertEqual(scheme["Colors:Selection"]["BackgroundNormal"], "81,71,171")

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
        defaults, scheme = _read(KDEGLOBALS), _read(SCHEME)
        self.assertEqual(defaults["General"]["ColorScheme"], "AboRawya")
        self.assertEqual(dict(defaults["General"]), {"ColorScheme": "AboRawya"})
        for group in scheme.sections():
            if group != "General":
                self.assertEqual(dict(defaults[group]), dict(scheme[group]), group)


if __name__ == "__main__":
    unittest.main()
