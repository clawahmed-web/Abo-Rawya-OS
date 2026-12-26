"""The packaged mascot artwork must be complete and addressable.

A missing file would not raise anywhere: the studio would silently fall back to
the old drawing and the user would see a different character. These tests look
at the package itself.
"""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import mascot_assets  # noqa: E402
from mascot_catalog import SPECIES, FORMS  # noqa: E402


class MascotAssetTests(unittest.TestCase):
    def test_the_manifest_covers_every_animal_in_the_catalog(self):
        for species in SPECIES:
            with self.subTest(species=species):
                self.assertTrue(mascot_assets.species_assets(species),
                                f"{species} ships no artwork")

    def test_every_manifest_entry_points_at_a_real_file(self):
        root = LIB / "assets" / "mascots"
        checked = 0
        for species, modes in mascot_assets._MANIFEST.items():
            for mode, relative in modes.items():
                with self.subTest(species=species, mode=mode):
                    path = root / relative
                    self.assertTrue(path.is_file(), f"missing artwork {relative}")
                    self.assertGreater(path.stat().st_size, 1000, f"{relative} is suspiciously small")
                    checked += 1
        self.assertGreater(checked, 90)

    def test_every_anchor_lands_on_the_character(self):
        """The bubble draws its overlay at the anchor; a miss puts it off the face."""
        root = LIB / "assets" / "mascots"
        try:
            from PyQt6.QtGui import QImage
        except ModuleNotFoundError as exc:
            raise unittest.SkipTest("PyQt6 is not installed here") from exc
        misses = []
        for species in SPECIES:
            for mode in FORMS:
                path = mascot_assets.asset_file(species, mode)
                self.assertIsNotNone(path, f"{species}/{mode} has no artwork")
                image = QImage(str(root / path) if not path.is_absolute() else str(path))
                image = image.convertToFormat(QImage.Format.Format_ARGB32)
                cx, cy, _ = mascot_assets.anchor(species, mode)
                x = min(max(int(cx * image.width()), 0), image.width() - 1)
                y = min(max(int(cy * image.height()), 0), image.height() - 1)
                alpha = (image.pixel(x, y) >> 24) & 0xFF
                if alpha < 200:
                    misses.append(f"{species}/{mode}: anchor at {x},{y} is transparent (alpha {alpha})")
        self.assertEqual(misses, [], "anchors off the character:\n" + "\n".join(misses))

    def test_the_drawing_count_is_not_inflated(self):
        """The studio must not claim more drawings than the pack holds."""
        appearances, drawings, per = mascot_assets.distinct_artwork()
        self.assertEqual(appearances, len(SPECIES) * len(FORMS))
        self.assertEqual(drawings, sum(count for count, _ in per.values()))
        real = set()
        for species in SPECIES:
            for mode in FORMS:
                real.add(str(mascot_assets.asset_file(species, mode)))
        self.assertEqual(drawings, len(real))
        self.assertLessEqual(drawings, appearances)
        for species, (count, modes) in per.items():
            self.assertGreaterEqual(count, 1, f"{species} has no artwork")
            self.assertEqual(modes, len(FORMS))

    def test_every_manifest_mode_is_a_catalog_mode(self):
        for species, modes in mascot_assets._MANIFEST.items():
            for mode in modes:
                with self.subTest(species=species, mode=mode):
                    self.assertIn(mode, FORMS)

    def test_a_missing_mode_falls_back_to_that_animal(self):
        species = next(s for s in SPECIES if mascot_assets.species_assets(s))
        exact = mascot_assets.asset_file(species, "normal")
        self.assertIsNotNone(exact)
        fallback = mascot_assets.asset_file(species, "a-mode-this-animal-does-not-have")
        self.assertEqual(fallback, exact)

    def test_an_unknown_animal_has_no_artwork_and_no_anchor(self):
        self.assertIsNone(mascot_assets.asset_file("unicorn", "normal"))
        self.assertEqual(mascot_assets.anchor("unicorn", "normal"), (0.5, 0.42, 0.3))

    def test_anchors_point_inside_the_image(self):
        for species in SPECIES:
            for mode in mascot_assets.species_assets(species):
                with self.subTest(species=species, mode=mode):
                    x, y, width = mascot_assets.anchor(species, mode)
                    self.assertGreater(x, 0.0)
                    self.assertLess(x, 1.0)
                    self.assertGreater(y, 0.0)
                    self.assertLess(y, 1.0)
                    self.assertGreater(width, 0.05)
                    self.assertLess(width, 1.0)


if __name__ == "__main__":
    unittest.main()
