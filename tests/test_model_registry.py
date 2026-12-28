"""The model catalogue: real sizes, a real licence, and what fits this machine."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import model_registry as registry


def model(model_id="small", ram=4000, vram=3000, licence="Apache-2.0", quant="q4_k_m"):
    return registry.entry(model_id, "family-a", "7B", quant, ram, vram, licence,
                          "/models/{}".format(model_id))


class EntryTests(unittest.TestCase):
    def test_a_complete_model_is_accepted(self):
        self.assertEqual(model()["id"], "small")

    def test_a_model_without_a_licence_is_refused(self):
        with self.assertRaises(ValueError):
            model(licence="  ")

    def test_an_unknown_licence_is_refused(self):
        with self.assertRaises(ValueError):
            model(licence="unknown")

    def test_a_quantisation_this_build_does_not_know_is_refused(self):
        with self.assertRaises(ValueError):
            model(quant="q9_9")

    def test_graphics_memory_above_memory_is_refused(self):
        with self.assertRaises(ValueError):
            model(ram=2000, vram=4000)

    def test_a_negative_need_is_refused(self):
        with self.assertRaises(ValueError):
            model(ram=-1)

    def test_a_model_without_an_id_is_refused(self):
        with self.assertRaises(ValueError):
            registry.entry("  ", "f", "7B", "q4_k_m", 100, 50, "MIT", "/m")

    def test_a_model_without_a_source_is_refused(self):
        with self.assertRaises(ValueError):
            registry.entry("m", "f", "7B", "q4_k_m", 100, 50, "MIT", "  ")


class CatalogueTests(unittest.TestCase):
    def test_every_model_is_kept(self):
        listed = registry.catalogue([model("a"), model("b")])
        self.assertEqual([item["id"] for item in listed], ["a", "b"])

    def test_the_same_id_twice_is_kept_once(self):
        listed = registry.catalogue([model("a"), model("a", ram=9000)])
        self.assertEqual(len(listed), 1)

    def test_a_catalogue_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            registry.catalogue("small")

    def test_an_entry_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            registry.catalogue(["small"])


class FitsTests(unittest.TestCase):
    def test_a_small_model_fits_a_small_machine(self):
        self.assertTrue(registry.fits(model(ram=4000, vram=2000), 8000, 4000))

    def test_a_model_needing_more_memory_does_not_fit(self):
        self.assertFalse(registry.fits(model(ram=16000, vram=2000), 8000, 4000))

    def test_a_model_needing_more_graphics_memory_does_not_fit(self):
        self.assertFalse(registry.fits(model(ram=4000, vram=3500), 8000, 3000))

    def test_an_unknown_memory_figure_is_refused(self):
        with self.assertRaises(ValueError):
            registry.fits(model(), "lots", 4000)


class FittingTests(unittest.TestCase):
    def test_only_the_models_that_fit_come_back(self):
        listed = [model("a", ram=2000, vram=1000), model("b", ram=30000, vram=3000)]
        self.assertEqual([item["id"] for item in registry.fitting(listed, 8000, 4000)], ["a"])

    def test_the_smallest_comes_first(self):
        listed = [model("big", ram=7000, vram=3000), model("small", ram=2000, vram=1000)]
        self.assertEqual([item["id"] for item in registry.fitting(listed, 8000, 4000)],
                         ["small", "big"])

    def test_the_largest_that_fits_is_named(self):
        listed = [model("small", ram=2000, vram=1000), model("big", ram=7000, vram=3000)]
        self.assertEqual(registry.largest_fitting(listed, 8000, 4000)["id"], "big")

    def test_nothing_fits_a_machine_that_is_too_small(self):
        self.assertIsNone(registry.largest_fitting([model(ram=9000)], 4000, 2000))

    def test_a_suggestion_is_not_a_choice(self):
        listed = [model("small", ram=2000, vram=1000)]
        self.assertEqual(registry.largest_fitting(listed, 8000, 4000)["id"], "small")


class LicenceTests(unittest.TestCase):
    def test_a_licence_is_shown_as_written(self):
        self.assertEqual(registry.licence_of(model())["licence"], "Apache-2.0")

    def test_a_model_that_does_not_say_its_licence_is_refused(self):
        kept = model()
        kept["licence"] = "unknown"
        self.assertEqual(registry.licence_of(kept)["state"], registry.REFUSED)

    def test_a_licence_answer_that_is_not_a_model_is_refused(self):
        with self.assertRaises(ValueError):
            registry.licence_of("Apache-2.0")


class SwapTests(unittest.TestCase):
    def test_another_model_can_be_swapped_in(self):
        result = registry.swap("small", [model("small"), model("big")], "big")
        self.assertEqual(result["state"], registry.OK)

    def test_a_model_that_is_not_in_the_catalogue_cannot_be_swapped_in(self):
        result = registry.swap("small", [model("small")], "huge")
        self.assertEqual(result["state"], registry.REFUSED)

    def test_swapping_to_the_running_model_changes_nothing(self):
        result = registry.swap("small", [model("small")], "small")
        self.assertEqual(result["state"], registry.REFUSED)

    def test_a_running_model_that_is_not_named_is_refused(self):
        with self.assertRaises(ValueError):
            registry.swap(7, [model("small")], "small")


class DescribeTests(unittest.TestCase):
    def test_a_swap_is_reported(self):
        result = registry.swap("a", [model("a"), model("b")], "b")
        self.assertTrue(registry.describe(result).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        result = registry.swap("a", [model("a")], "z")
        self.assertTrue(registry.describe(result).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            registry.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
