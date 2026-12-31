"""A hundred templates that are actually usable."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import theme_catalog as themes


class CatalogueTests(unittest.TestCase):
    def test_there_are_a_hundred(self):
        self.assertEqual(len(themes.catalogue()), 100)

    def test_every_id_is_unique(self):
        ids = [entry["id"] for entry in themes.catalogue()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_the_catalogue_is_the_same_every_time(self):
        self.assertEqual(themes.catalogue(), themes.catalogue())

    def test_every_entry_has_colours(self):
        for entry in themes.catalogue():
            self.assertEqual(set(entry["colors"]), {"background", "text", "accent"})

    def test_every_entry_has_a_radius(self):
        for entry in themes.catalogue():
            self.assertIn(entry["radius"], themes.RADII)

    def test_every_entry_has_a_motion_setting(self):
        for entry in themes.catalogue():
            self.assertIn(entry["motion"], themes.MOTIONS)

    def test_every_entry_has_a_density(self):
        for entry in themes.catalogue():
            self.assertIn(entry["density"], themes.DENSITIES)

    def test_every_entry_carries_its_contrast(self):
        for entry in themes.catalogue():
            self.assertGreaterEqual(entry["contrast"], themes.MIN_CONTRAST)

    def test_ten_families_are_represented(self):
        families = {entry["family"] for entry in themes.catalogue()}
        self.assertEqual(len(families), 10)

    def test_each_family_has_ten(self):
        for family, _ in themes.FAMILIES:
            self.assertEqual(len(themes.by_family(family)), 10)

    def test_a_family_that_is_not_there_is_refused(self):
        with self.assertRaises(ValueError):
            themes.by_family("neon")


class ContrastTests(unittest.TestCase):
    def test_black_on_white_is_the_maximum(self):
        self.assertEqual(themes.contrast("#000000", "#ffffff"), 21.0)

    def test_the_same_colour_has_no_contrast(self):
        self.assertEqual(themes.contrast("#123456", "#123456"), 1.0)

    def test_a_short_colour_is_refused(self):
        with self.assertRaises(ValueError):
            themes.contrast("#fff", "#000000")

    def test_a_colour_without_the_hash_is_refused(self):
        with self.assertRaises(ValueError):
            themes.luminance("ffffff")

    def test_a_colour_that_is_not_hex_is_refused(self):
        with self.assertRaises(ValueError):
            themes.luminance("#zzzzzz")

    def test_a_colour_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            themes.luminance(123456)

    def test_no_shipped_entry_is_flagged(self):
        self.assertEqual(themes.low_contrast(), [])

    def test_a_weak_pair_is_flagged(self):
        weak = {"id": "x", "colors": {"background": "#777777", "text": "#888888",
                                     "accent": "#000000"}, "contrast": 1.24}
        self.assertEqual(themes.low_contrast([weak]), ["x"])


class CustomiseTests(unittest.TestCase):
    def setUp(self):
        self.entry = themes.catalogue()[0]

    def test_a_colour_change_lands(self):
        changed = themes.customise(self.entry, {"accent": "#ff0000"})
        self.assertEqual(changed["colors"]["accent"], "#ff0000")

    def test_the_original_is_not_touched(self):
        before = dict(self.entry["colors"])
        themes.customise(self.entry, {"accent": "#ff0000"})
        self.assertEqual(self.entry["colors"], before)

    def test_the_contrast_is_recomputed(self):
        changed = themes.customise(self.entry, {"text": "#000000", "background": "#ffffff"})
        self.assertEqual(changed["contrast"], 21.0)

    def test_a_radius_change_lands(self):
        self.assertEqual(themes.customise(self.entry, {"radius": "round"})["radius"], "round")

    def test_a_bad_radius_is_refused(self):
        with self.assertRaises(ValueError):
            themes.customise(self.entry, {"radius": "square"})

    def test_a_bad_motion_is_refused(self):
        with self.assertRaises(ValueError):
            themes.customise(self.entry, {"motion": "wild"})

    def test_a_bad_density_is_refused(self):
        with self.assertRaises(ValueError):
            themes.customise(self.entry, {"density": "huge"})

    def test_an_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            themes.customise(self.entry, {"font": "x"})

    def test_a_bad_colour_is_refused(self):
        with self.assertRaises(ValueError):
            themes.customise(self.entry, {"accent": "red"})

    def test_an_entry_without_colours_is_refused(self):
        with self.assertRaises(ValueError):
            themes.customise({"id": "x"}, {"accent": "#ff0000"})

    def test_changes_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            themes.customise(self.entry, ["radius"])


class LineTests(unittest.TestCase):
    def test_the_line_counts_the_templates(self):
        self.assertIn("100", themes.describe(100, []))

    def test_the_line_mentions_weak_contrast(self):
        self.assertIn("التباين", themes.describe(100, ["x"]))

    def test_the_line_says_they_are_settings(self):
        self.assertIn("مش رسومات", themes.describe(100, []))


class SourceTests(unittest.TestCase):
    def test_the_module_writes_nothing(self):
        source = (LIB / "theme_catalog.py").read_text(encoding="utf-8")
        for name in ("import os", "open(", "subprocess", "socket", "shutil"):
            self.assertNotIn(name, source)

    def test_the_families_and_palettes_are_ten_each(self):
        self.assertEqual(len(themes.FAMILIES), 10)
        self.assertEqual(len(themes.PALETTES), 10)


if __name__ == "__main__":
    unittest.main()
