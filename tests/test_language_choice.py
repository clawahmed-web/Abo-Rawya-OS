"""The chosen language is kept, and Arabic runs the interface from the right."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from language_choice import (DEFAULT, LANGUAGES, LTR, OK, REFUSED, RTL, clean, describe,
                             direction, name, normalize, offers, remember, set_language)


class NormalizeTests(unittest.TestCase):
    def test_a_plain_code_is_kept(self):
        self.assertEqual(normalize("ar"), "ar")

    def test_a_country_tag_falls_back_to_the_language(self):
        self.assertEqual(normalize("ar-EG"), "ar")

    def test_an_underscore_tag_is_read_too(self):
        self.assertEqual(normalize("en_US"), "en")

    def test_upper_case_is_read(self):
        self.assertEqual(normalize("EN"), "en")

    def test_spaces_around_the_code_are_ignored(self):
        self.assertEqual(normalize("  ar  "), "ar")

    def test_a_language_the_image_does_not_carry_is_refused(self):
        with self.assertRaises(ValueError):
            normalize("fr")

    def test_an_empty_code_is_refused(self):
        with self.assertRaises(ValueError):
            normalize("   ")

    def test_something_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            normalize(1)


class CleanTests(unittest.TestCase):
    def test_nothing_saved_gives_the_default(self):
        self.assertEqual(clean({}), DEFAULT)

    def test_a_saved_language_is_kept(self):
        self.assertEqual(clean({"language": "en"}), "en")

    def test_a_saved_tag_is_read(self):
        self.assertEqual(clean({"language": "ar-EG"}), "ar")

    def test_junk_falls_back_to_the_default(self):
        self.assertEqual(clean({"language": "klingon"}), DEFAULT)

    def test_settings_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            clean("ar")

    def test_the_default_is_one_of_the_languages(self):
        self.assertIn(DEFAULT, LANGUAGES)


class DirectionTests(unittest.TestCase):
    def test_arabic_runs_from_the_right(self):
        self.assertEqual(direction("ar"), RTL)

    def test_english_runs_from_the_left(self):
        self.assertEqual(direction("en"), LTR)

    def test_the_direction_of_a_country_tag_is_read(self):
        self.assertEqual(direction("ar-EG"), RTL)

    def test_an_unknown_language_has_no_direction(self):
        with self.assertRaises(ValueError):
            direction("fr")


class MenuTests(unittest.TestCase):
    def test_every_language_is_offered(self):
        self.assertEqual([item["code"] for item in offers()], list(LANGUAGES))

    def test_each_offer_carries_its_name(self):
        self.assertTrue(all(item["name"] for item in offers()))

    def test_arabic_is_named_in_arabic(self):
        self.assertEqual(name("ar"), "العربية")

    def test_english_is_named_in_english(self):
        self.assertEqual(name("en"), "English")

    def test_an_unknown_language_has_no_name(self):
        with self.assertRaises(ValueError):
            name("fr")


class ChangeTests(unittest.TestCase):
    def test_moving_to_another_language_needs_a_restart(self):
        result = set_language({}, "en")
        self.assertEqual(result["state"], OK)
        self.assertTrue(result["restart"])

    def test_a_change_carries_the_new_direction(self):
        self.assertEqual(set_language({"language": "en"}, "ar")["direction"], RTL)

    def test_a_change_remembers_where_it_came_from(self):
        self.assertEqual(set_language({"language": "en"}, "ar")["previous"], "en")

    def test_the_same_language_changes_nothing(self):
        result = set_language({"language": "en"}, "EN")
        self.assertEqual(result["state"], REFUSED)
        self.assertFalse(result["restart"])

    def test_a_refusal_says_which_language_is_in_use(self):
        self.assertIn("English", set_language({"language": "en"}, "en")["reason"])

    def test_an_unknown_language_is_refused(self):
        with self.assertRaises(ValueError):
            set_language({}, "fr")

    def test_describe_reports_a_change(self):
        self.assertTrue(describe(set_language({}, "en")).startswith("Done:"))

    def test_describe_reports_no_change(self):
        self.assertTrue(describe(set_language({}, "ar")).startswith("Nothing changed:"))

    def test_describe_refuses_a_foreign_result(self):
        with self.assertRaises(ValueError):
            describe({"state": "maybe"})


class RememberTests(unittest.TestCase):
    def test_the_choice_is_written_into_the_settings(self):
        self.assertEqual(remember({}, "en")["language"], "en")

    def test_the_other_settings_are_kept(self):
        kept = remember({"scale": 150, "language": "ar"}, "en")
        self.assertEqual(kept["scale"], 150)
        self.assertEqual(kept["language"], "en")

    def test_the_original_settings_are_not_edited(self):
        original = {"language": "ar"}
        remember(original, "en")
        self.assertEqual(original["language"], "ar")

    def test_a_country_tag_is_saved_plain(self):
        self.assertEqual(remember({}, "en-GB")["language"], "en")

    def test_an_unknown_choice_is_refused(self):
        with self.assertRaises(ValueError):
            remember({}, "fr")

    def test_a_kept_choice_is_read_back(self):
        self.assertEqual(clean(remember({}, "en")), "en")

    def test_a_kept_choice_survives_the_next_clean(self):
        self.assertEqual(clean(remember({"scale": 200}, "en")), "en")


if __name__ == "__main__":
    unittest.main()
