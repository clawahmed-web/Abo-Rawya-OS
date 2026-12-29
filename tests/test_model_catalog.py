"""A withdrawn model is a fact to report, not something to keep trying."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import model_catalog

OLD = "@cf/meta/llama-3.2-3b-instruct"
NEW = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
CATALOGUE = [
    {"name": OLD, "deprecated_on": "2026-11-20"},
    {"name": NEW},
    {"name": "@cf/openai/gpt-oss-20b"},
]


class CheckTests(unittest.TestCase):
    def test_a_model_that_is_fine_passes(self):
        self.assertTrue(model_catalog.check([NEW], CATALOGUE)["ok"])

    def test_a_withdrawn_model_fails_the_check(self):
        self.assertFalse(model_catalog.check([OLD], CATALOGUE)["ok"])

    def test_a_withdrawn_model_carries_its_date(self):
        report = model_catalog.check([OLD], CATALOGUE)
        self.assertEqual(report["gone"][0]["since"], "2026-11-20")

    def test_a_withdrawn_model_carries_a_reason(self):
        report = model_catalog.check([OLD], CATALOGUE)
        self.assertEqual(report["gone"][0]["reason"], model_catalog.GONE)

    def test_an_unknown_model_is_reported_separately(self):
        report = model_catalog.check(["@cf/nobody/model"], CATALOGUE)
        self.assertEqual(report["unknown"][0]["model"], "@cf/nobody/model")
        self.assertEqual(report["gone"], [])

    def test_an_unknown_model_says_it_is_unknown(self):
        report = model_catalog.check(["@cf/nobody/model"], CATALOGUE)
        self.assertEqual(report["unknown"][0]["reason"], model_catalog.UNKNOWN)

    def test_the_fine_models_are_listed(self):
        report = model_catalog.check([NEW, OLD], CATALOGUE)
        self.assertEqual(report["fine"], [NEW])

    def test_the_check_counts_what_it_looked_at(self):
        self.assertEqual(model_catalog.check([NEW, OLD], CATALOGUE)["checked"], 2)

    def test_a_repeated_model_is_counted_once(self):
        self.assertEqual(model_catalog.check([NEW, NEW], CATALOGUE)["checked"], 1)

    def test_an_empty_model_list_is_refused(self):
        with self.assertRaises(ValueError):
            model_catalog.check([], CATALOGUE)

    def test_a_blank_model_id_is_refused(self):
        with self.assertRaises(ValueError):
            model_catalog.check(["  "], CATALOGUE)

    def test_a_catalogue_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            model_catalog.check([NEW], {"name": NEW})

    def test_a_catalogue_row_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            model_catalog.check([NEW], [{"deprecated_on": "2026-01-01"}])

    def test_a_blank_withdrawal_date_is_refused(self):
        with self.assertRaises(ValueError):
            model_catalog.check([NEW], [{"name": NEW, "deprecated_on": "  "}])

    def test_a_model_with_no_withdrawal_date_is_available(self):
        report = model_catalog.check([NEW], [{"name": NEW, "deprecated_on": None}])
        self.assertTrue(report["ok"])


class ReplacementTests(unittest.TestCase):
    def test_a_replacement_comes_from_the_same_family(self):
        self.assertEqual(model_catalog.replacement_for(OLD, CATALOGUE), NEW)

    def test_a_model_with_no_family_left_has_no_replacement(self):
        catalogue = [{"name": "@cf/meta/other", "deprecated_on": "2026-01-01"}]
        self.assertIsNone(model_catalog.replacement_for(OLD, catalogue))

    def test_a_withdrawn_model_is_never_offered_as_its_own_replacement(self):
        self.assertNotEqual(model_catalog.replacement_for(OLD, [{"name": OLD, "deprecated_on": "2026-11-20"}]), OLD)

    def test_another_family_is_not_offered(self):
        self.assertIsNone(model_catalog.replacement_for(OLD, [{"name": "@cf/openai/gpt-oss-20b"}]))

    def test_the_family_of_a_model_id_is_its_prefix(self):
        self.assertEqual(model_catalog.family("@cf/meta/llama-3.2-3b-instruct"), "@cf/meta/")

    def test_a_short_id_is_its_own_family(self):
        self.assertEqual(model_catalog.family("bare-model"), "bare-model")

    def test_a_blank_id_has_no_family(self):
        with self.assertRaises(ValueError):
            model_catalog.family(" ")


if __name__ == "__main__":
    unittest.main()
