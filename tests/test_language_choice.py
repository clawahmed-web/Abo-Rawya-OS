"""The interface language: every language Windows carries, English by default."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import language_choice


class TheList(unittest.TestCase):
    def test_the_default_is_english(self):
        self.assertEqual(language_choice.DEFAULT, "en-US")

    def test_the_default_is_one_of_the_languages(self):
        self.assertIn(language_choice.DEFAULT, [tag for tag, _ in language_choice.WINDOWS])

    def test_the_list_is_the_whole_windows_list_not_a_pair(self):
        self.assertGreater(len(language_choice.WINDOWS), 90)

    def test_every_tag_is_well_formed_and_unique(self):
        tags = [tag for tag, _ in language_choice.WINDOWS]
        self.assertEqual(len(tags), len(set(tags)))
        for tag in tags:
            parts = tag.split("-")
            self.assertGreaterEqual(len(parts), 2)
            self.assertTrue(parts[-1].isupper())
            self.assertTrue(parts[0].islower())

    def test_every_language_has_an_english_name(self):
        for tag, label in language_choice.WINDOWS:
            self.assertTrue(label.strip())
            self.assertNotEqual(label.strip(), tag)

    def test_the_list_is_in_name_order(self):
        names = [label for _, label in language_choice.WINDOWS]
        self.assertEqual(names, sorted(names))

    def test_arabic_and_english_are_both_there(self):
        tags = {tag.split("-")[0] for tag, _ in language_choice.WINDOWS}
        self.assertIn("ar", tags)
        self.assertIn("en", tags)


class Reading(unittest.TestCase):
    def test_a_full_tag_is_kept(self):
        self.assertEqual(language_choice.normalize("fr-FR"), "fr-FR")

    def test_lower_case_and_underscores_are_read(self):
        self.assertEqual(language_choice.normalize("fr_fr"), "fr-FR")
        self.assertEqual(language_choice.normalize("JA-jp"), "ja-JP")

    def test_a_bare_language_resolves_to_its_primary_tag(self):
        self.assertEqual(language_choice.normalize("ar"), "ar-SA")
        self.assertEqual(language_choice.normalize("en"), "en-US")

    def test_a_region_windows_does_not_carry_as_a_display_language_still_resolves(self):
        # The owner's own locale: Arabic (Egypt) is a locale, not a display language.
        self.assertEqual(language_choice.normalize("ar-EG"), "ar-SA")
        self.assertEqual(language_choice.normalize("en-AU"), "en-US")

    def test_a_language_windows_does_not_carry_is_refused(self):
        for bad in ("xx-YY", "klingon", "zz"):
            with self.assertRaises(ValueError):
                language_choice.normalize(bad)

    def test_an_empty_or_non_text_language_is_refused(self):
        for bad in ("", "   ", None, 5):
            with self.assertRaises(ValueError):
                language_choice.normalize(bad)


class Saved(unittest.TestCase):
    def test_nothing_saved_gives_english(self):
        self.assertEqual(language_choice.clean({}), "en-US")

    def test_a_saved_language_is_kept(self):
        self.assertEqual(language_choice.clean({"language": "de-DE"}), "de-DE")

    def test_a_saved_bare_language_is_kept(self):
        self.assertEqual(language_choice.clean({"language": "ar"}), "ar-SA")

    def test_junk_falls_back_to_english_instead_of_failing_to_start(self):
        self.assertEqual(language_choice.clean({"language": "not-a-language"}), "en-US")
        self.assertEqual(language_choice.clean({"language": None}), "en-US")

    def test_settings_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            language_choice.clean("language=ar")


class Direction(unittest.TestCase):
    def test_the_right_to_left_languages_run_from_the_right(self):
        for tag in ("ar-SA", "he-IL", "fa-IR", "ur-PK", "ug-CN", "prs-AF"):
            self.assertEqual(language_choice.direction(tag), language_choice.RTL, tag)

    def test_everything_else_runs_from_the_left(self):
        for tag in ("en-US", "de-DE", "ja-JP", "fr-FR", "zh-CN"):
            self.assertEqual(language_choice.direction(tag), language_choice.LTR, tag)

    def test_the_direction_of_a_region_is_the_direction_of_its_language(self):
        self.assertEqual(language_choice.direction("ar-EG"), language_choice.RTL)

    def test_an_unknown_language_has_no_direction(self):
        with self.assertRaises(ValueError):
            language_choice.direction("xx-YY")

    def test_is_rtl_agrees_with_direction(self):
        self.assertTrue(language_choice.is_rtl("he-IL"))
        self.assertFalse(language_choice.is_rtl("en-GB"))


class Changing(unittest.TestCase):
    def test_changing_to_arabic_moves_the_direction(self):
        result = language_choice.set_language({"language": "en-US"}, "ar")
        self.assertEqual(result["state"], language_choice.OK)
        self.assertEqual(result["language"], "ar-SA")
        self.assertEqual(result["direction"], language_choice.RTL)

    def test_the_same_language_changes_nothing(self):
        result = language_choice.set_language({"language": "ar-SA"}, "ar-EG")
        self.assertEqual(result["state"], language_choice.REFUSED)
        self.assertEqual(result["language"], "ar-SA")

    def test_no_restart_is_needed_for_the_choice_itself(self):
        result = language_choice.set_language({}, "de-DE")
        self.assertFalse(result["restart"])

    def test_the_answer_admits_the_interface_words_do_not_follow_yet(self):
        # Honest flag: the text catalogue is a later patch, and a caller must not
        # read this result as "every screen now speaks German".
        result = language_choice.set_language({}, "de-DE")
        self.assertFalse(result["text_follows"])

    def test_an_unknown_language_is_refused_when_changing(self):
        with self.assertRaises(ValueError):
            language_choice.set_language({}, "xx-YY")


class Remembering(unittest.TestCase):
    def test_the_language_is_kept_with_the_other_settings(self):
        kept = language_choice.remember({"theme": "aurora", "language": "en-US"}, "ar")
        self.assertEqual(kept["language"], "ar-SA")
        self.assertEqual(kept["theme"], "aurora")

    def test_the_settings_handed_in_are_not_modified(self):
        settings = {"language": "en-US"}
        language_choice.remember(settings, "ar")
        self.assertEqual(settings["language"], "en-US")

    def test_remembering_needs_a_mapping(self):
        with self.assertRaises(ValueError):
            language_choice.remember([], "ar")


class Offers(unittest.TestCase):
    def test_every_language_is_offered_once(self):
        offers = language_choice.offers()
        self.assertEqual(len(offers), len(language_choice.WINDOWS))
        self.assertEqual(len({o["code"] for o in offers}), len(offers))

    def test_each_offer_carries_its_name_and_direction(self):
        for offer in language_choice.offers():
            self.assertEqual(sorted(offer), ["code", "default", "direction", "name"])
            self.assertIn(offer["direction"], (language_choice.RTL, language_choice.LTR))

    def test_exactly_one_offer_is_the_default_and_it_is_english(self):
        defaults = [o for o in language_choice.offers() if o["default"]]
        self.assertEqual(len(defaults), 1)
        self.assertEqual(defaults[0]["code"], "en-US")


class Describing(unittest.TestCase):
    def test_a_change_reads_as_done(self):
        text = language_choice.describe(language_choice.set_language({}, "ar"))
        self.assertTrue(text.startswith("Done:"))
        self.assertIn("Arabic", text)

    def test_a_refusal_reads_as_nothing_changed(self):
        text = language_choice.describe(language_choice.set_language({"language": "ar"}, "ar-SA"))
        self.assertTrue(text.startswith("Nothing changed:"))

    def test_something_that_is_not_a_change_is_refused(self):
        with self.assertRaises(ValueError):
            language_choice.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
