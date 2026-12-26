"""The companion has to read as solid, not as a sticker.

The owner asked for depth and a highlight on the mascot inside the island's
circle. These checks hold the two things that make that work and the two
things that would break it: light above and shade below, a background that
stays transparent, and the same size as the flat artwork.
"""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])

import mascot_render  # noqa: E402


def luminance(colour):
    return 0.2126 * colour.red() + 0.7152 * colour.green() + 0.0722 * colour.blue()


def band_mean(image, top, bottom):
    total = 0.0
    counted = 0
    for y in range(int(image.height() * top), int(image.height() * bottom)):
        for x in range(image.width()):
            pixel = image.pixelColor(x, y)
            if pixel.alpha() > 200:
                total += luminance(pixel)
                counted += 1
    return total / counted if counted else 0.0


class VolumeTests(unittest.TestCase):
    def setUp(self):
        mascot_render.clear_cache()

    def test_shaded_pixmap_keeps_the_size(self):
        flat = mascot_render.mascot_pixmap("white_cat", "normal", 64)
        shaded = mascot_render.shaded_pixmap("white_cat", "normal", 64)
        self.assertIsNotNone(flat)
        self.assertIsNotNone(shaded)
        self.assertEqual((shaded.width(), shaded.height()), (flat.width(), flat.height()))

    def test_light_above_and_shade_below(self):
        """Measured against the flat artwork: the crown lifts, the base sinks."""
        flat = mascot_render.mascot_pixmap("white_cat", "normal", 128).toImage()
        shaded = mascot_render.shaded_pixmap("white_cat", "normal", 128).toImage()
        self.assertGreater(band_mean(shaded, 0.10, 0.35), band_mean(flat, 0.10, 0.35) + 6.0,
                           "the crown should catch more light than the flat artwork")
        self.assertLess(band_mean(shaded, 0.72, 0.95), band_mean(flat, 0.72, 0.95) - 20.0,
                        "the base should sit in shade the flat artwork does not have")

    def test_background_stays_transparent(self):
        image = mascot_render.shaded_pixmap("white_cat", "normal", 96).toImage()
        for x, y in ((0, 0), (image.width() - 1, 0), (0, image.height() - 1),
                     (image.width() - 1, image.height() - 1)):
            self.assertEqual(image.pixelColor(x, y).alpha(), 0)

    def test_flat_artwork_is_untouched(self):
        """Shading a copy must not paint over the cached flat pixmap."""
        before = mascot_render.mascot_pixmap("white_cat", "normal", 96).toImage()
        crown = band_mean(before, 0.10, 0.35)
        base = band_mean(before, 0.72, 0.95)
        mascot_render.shaded_pixmap("white_cat", "normal", 96)
        after = mascot_render.mascot_pixmap("white_cat", "normal", 96).toImage()
        self.assertAlmostEqual(band_mean(after, 0.10, 0.35), crown, places=3)
        self.assertAlmostEqual(band_mean(after, 0.72, 0.95), base, places=3)

    def test_empty_image_is_safe(self):
        self.assertTrue(mascot_render.shade_volume(QImage()).isNull())

    def test_missing_artwork_returns_none(self):
        self.assertIsNone(mascot_render.shaded_pixmap("no_such_animal", "normal", 48))

    def test_cache_is_cleared(self):
        mascot_render.shaded_pixmap("white_cat", "normal", 48)
        mascot_render.clear_cache()
        self.assertEqual(mascot_render._CACHE, {})


if __name__ == "__main__":
    unittest.main()
