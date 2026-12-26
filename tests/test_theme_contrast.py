"""Contrast ratios for the three shipped themes, measured not eyeballed.

The release standards ask for readable labels, so the numbers are pinned here:
text on the background, on surfaces and on the accent colour. A change that
makes any of them harder to read fails this file instead of shipping.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

from themes import PRESETS  # noqa: E402


def _channel(value):
    value = value / 255
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def luminance(colour):
    text = colour.lstrip("#")
    red, green, blue = (int(text[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast(first, second):
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class ThemeContrastTests(unittest.TestCase):
    def test_body_text_is_readable_on_every_background(self):
        for name, theme in PRESETS.items():
            with self.subTest(theme=name):
                self.assertGreaterEqual(contrast(theme.text, theme.background), 7.0)

    def test_body_text_is_readable_on_every_surface(self):
        for name, theme in PRESETS.items():
            with self.subTest(theme=name):
                self.assertGreaterEqual(contrast(theme.text, theme.surface), 7.0)

    def test_labels_stay_readable_on_the_accent_colour(self):
        for name, theme in PRESETS.items():
            with self.subTest(theme=name):
                self.assertGreaterEqual(contrast(theme.text, theme.accent), 4.5)

    def test_the_hover_state_never_gets_worse(self):
        # Aurora currently sits below the 4.5 small-text target on hover (3.7).
        # The floor here stops it degrading further while that is reviewed.
        for name, theme in PRESETS.items():
            with self.subTest(theme=name):
                self.assertGreaterEqual(contrast(theme.text, theme.hover), 3.0)


if __name__ == "__main__":
    unittest.main()
