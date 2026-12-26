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
