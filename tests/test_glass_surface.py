"""The glass is a real blur, cached until something moves."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import glass_budget  # noqa: E402

try:
    from PyQt6.QtCore import QRect, QRectF
    from PyQt6.QtGui import QColor, QImage, QPainter
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import glass_surface  # noqa: E402

app = QApplication.instance() or QApplication([])


def wallpaper(width=400, height=300):
    """A picture with hard edges, so a blur is visible in the pixels."""
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(image)
    painter.fillRect(0, 0, width // 2, height, QColor("#e07a3c"))
    painter.fillRect(width // 2, 0, width // 2, height, QColor("#1b2340"))
    painter.end()
    from PyQt6.QtGui import QPixmap
    return QPixmap.fromImage(image)


class Radius(unittest.TestCase):
    def test_the_radius_stays_inside_the_material(self):
        self.assertEqual(glass_surface.clamp_radius(4), glass_surface.MIN_RADIUS)
        self.assertEqual(glass_surface.clamp_radius(60), glass_surface.MAX_RADIUS)
        self.assertEqual(glass_surface.clamp_radius(20), 20)

    def test_a_radius_is_a_whole_number(self):
        with self.assertRaises(ValueError):
            glass_surface.clamp_radius(20.5)


class Frost(unittest.TestCase):
    def test_the_blur_is_cached_until_something_moves(self):
        frost = glass_surface.Frost()
        picture = wallpaper()
        rect = QRect(0, 0, 120, 80)
        first = frost.frosted(picture, rect)
        second = frost.frosted(picture, rect)
        self.assertIs(first, second)
        self.assertEqual(frost.blur_passes, 1)
        frost.dirty()
        frost.frosted(picture, rect)
        self.assertEqual(frost.blur_passes, 2)

    def test_a_panel_over_the_budget_falls_back_instead_of_disappearing(self):
        frost = glass_surface.Frost(budget=glass_budget.checked(0, 20))
        out = frost.frosted(wallpaper(), QRect(0, 0, 60, 60))
        self.assertIsNotNone(out)
        self.assertEqual(frost.fallback_frames, 1)
        self.assertEqual(frost.blur_passes, 0)

    def test_no_wallpaper_is_no_frost_and_no_crash(self):
        frost = glass_surface.Frost()
        self.assertIsNone(frost.frosted(None, QRect(0, 0, 10, 10)))

    def test_the_frost_covers_the_panel_it_was_asked_for(self):
        frost = glass_surface.Frost()
        out = frost.frosted(wallpaper(), QRect(10, 20, 90, 70))
        self.assertEqual((out.width(), out.height()), (90, 70))

    def test_the_blur_really_moves_pixels(self):
        picture = wallpaper()
        # The crop crosses the wallpaper's hard colour edge, so a blur has to move it.
        rect = QRect(140, 0, 120, 80)
        sharp = picture.copy(rect)
        soft = glass_surface.blur(sharp, 24)
        # The hard colour edge in the middle cannot survive a blur.
        self.assertNotEqual(sharp.toImage().pixelColor(60, 40).name(),
                            soft.toImage().pixelColor(60, 40).name())

    def test_a_zero_radius_returns_the_picture_untouched(self):
        picture = wallpaper()
        self.assertIs(glass_surface.blur(picture, 0), picture)

    def test_a_bad_radius_is_refused(self):
        for bad in (-1, 2.5, "20"):
            with self.assertRaises(ValueError):
                glass_surface.blur(wallpaper(), bad)


class Painting(unittest.TestCase):
    def painted(self, hover=False, frosted=None, radius=22):
        image = QImage(200, 120, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor(0, 0, 0, 0))
        painter = QPainter(image)
        glass_surface.paint_glass(painter, QRectF(0, 0, 200, 120), frosted, radius, hover)
        painter.end()
        return image

    def test_the_glass_puts_a_tint_over_the_panel(self):
        image = self.painted()
        centre = image.pixelColor(100, 60)
        self.assertGreater(centre.alpha(), 0)

    def test_hover_makes_the_panel_brighter(self):
        plain = self.painted().pixelColor(100, 60)
        hovered = self.painted(hover=True).pixelColor(100, 60)
        self.assertGreater(hovered.red() + hovered.green() + hovered.blue(),
                           plain.red() + plain.green() + plain.blue())

    def test_the_top_edge_is_lighter_than_the_bottom(self):
        image = self.painted()
        top = image.pixelColor(100, 3)
        bottom = image.pixelColor(100, 116)
        self.assertGreater(top.red() + top.green() + top.blue(),
                           bottom.red() + bottom.green() + bottom.blue())

    def test_a_frosted_pixmap_is_used_when_one_is_given(self):
        picture = wallpaper(200, 120)
        with_frost = self.painted(frosted=picture).pixelColor(20, 60)
        without = self.painted().pixelColor(20, 60)
        self.assertNotEqual(with_frost.name(), without.name())


if __name__ == "__main__":
    unittest.main()
