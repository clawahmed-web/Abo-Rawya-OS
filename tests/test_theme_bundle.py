"""A theme goes out as text, comes back checked, and one step back is always there."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import theme_bundle as bundle

THEME = {
    "name": "Night",
    "colours": {"background": "#101820", "surface": "#1b2733", "text": "#f2f2f2",
                "accent": "#3fa7d6", "warning": "#f2b134", "danger": "#e4572e"},
    "font": "Noto Sans Arabic",
}


def theme(name="Night", accent="#3fa7d6"):
    made = dict(THEME)
    made["colours"] = dict(THEME["colours"])
    made["colours"]["accent"] = accent
    made["name"] = name
    return made


class ValidateTests(unittest.TestCase):
    def test_a_complete_theme_is_accepted(self):
        self.assertEqual(bundle.validate(THEME)["name"], "Night")

    def test_a_missing_colour_is_refused(self):
        broken = theme()
        del broken["colours"]["accent"]
        with self.assertRaises(ValueError):
            bundle.validate(broken)

    def test_a_colour_that_is_not_hex_is_refused(self):
        with self.assertRaises(ValueError):
            bundle.validate(theme(accent="blue"))

    def test_a_short_hex_colour_is_accepted(self):
        self.assertEqual(bundle.validate(theme(accent="#abc"))["colours"]["accent"], "#abc")

    def test_a_theme_without_a_name_is_refused(self):
        broken = theme()
        broken["name"] = "   "
        with self.assertRaises(ValueError):
            bundle.validate(broken)

    def test_a_theme_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            bundle.validate("Night")

    def test_a_theme_without_colours_is_refused(self):
        with self.assertRaises(ValueError):
            bundle.validate({"name": "Night"})

    def test_colours_are_read_in_lower_case(self):
        self.assertEqual(bundle.validate(theme(accent="#ABC"))["colours"]["accent"], "#abc")

    def test_every_role_the_owner_sees_is_required(self):
        for role in bundle.ROLES:
            broken = theme()
            del broken["colours"][role]
            with self.assertRaises(ValueError):
                bundle.validate(broken)


class ExportTests(unittest.TestCase):
    def test_the_text_carries_the_theme_name(self):
        self.assertIn('"name": "Night"', bundle.export_bundle(THEME))

    def test_the_text_carries_the_format(self):
        self.assertIn('"format": 1', bundle.export_bundle(THEME))

    def test_the_text_ends_with_one_newline(self):
        text = bundle.export_bundle(THEME)
        self.assertTrue(text.endswith("\n"))
        self.assertFalse(text.endswith("\n\n"))

    def test_a_broken_theme_cannot_be_exported(self):
        with self.assertRaises(ValueError):
            bundle.export_bundle(theme(accent="blue"))


class ImportTests(unittest.TestCase):
    def test_a_theme_exported_comes_back_the_same(self):
        read = bundle.import_bundle(bundle.export_bundle(THEME))
        self.assertEqual(read["state"], bundle.OK)
        self.assertEqual(read["theme"]["colours"], bundle.validate(THEME)["colours"])

    def test_an_empty_text_is_refused(self):
        self.assertEqual(bundle.import_bundle("")["state"], bundle.REFUSED)

    def test_text_that_is_not_a_theme_is_refused(self):
        self.assertEqual(bundle.import_bundle("hello")["state"], bundle.REFUSED)

    def test_a_theme_from_another_version_is_refused(self):
        text = bundle.export_bundle(THEME).replace('"format": 1', '"format": 9')
        result = bundle.import_bundle(text)
        self.assertEqual(result["state"], bundle.REFUSED)
        self.assertIn("version", result["reason"])

    def test_a_theme_with_a_bad_colour_is_refused(self):
        text = bundle.export_bundle(THEME).replace("#3fa7d6", "blue")
        self.assertEqual(bundle.import_bundle(text)["state"], bundle.REFUSED)

    def test_a_refused_import_carries_no_theme(self):
        self.assertIsNone(bundle.import_bundle("hello")["theme"])

    def test_a_refusal_says_what_is_wrong(self):
        text = bundle.export_bundle(THEME).replace("#3fa7d6", "blue")
        self.assertIn("accent", bundle.import_bundle(text)["reason"])

    def test_text_that_is_too_long_is_refused(self):
        self.assertEqual(bundle.import_bundle("x" * 50000)["state"], bundle.REFUSED)

    def test_a_json_list_is_refused(self):
        self.assertEqual(bundle.import_bundle("[1, 2]")["state"], bundle.REFUSED)


class HistoryTests(unittest.TestCase):
    def test_the_new_theme_goes_to_the_front(self):
        kept = bundle.keep([bundle.validate(theme("Day"))], theme("Night"))
        self.assertEqual(kept[0]["name"], "Night")

    def test_the_older_theme_is_kept_behind_it(self):
        kept = bundle.keep([bundle.validate(theme("Day"))], theme("Night"))
        self.assertEqual(kept[1]["name"], "Day")

    def test_the_same_theme_is_not_kept_twice(self):
        kept = bundle.keep([bundle.validate(THEME)], THEME)
        self.assertEqual(len(kept), 1)

    def test_the_history_is_bounded(self):
        history = []
        for index in range(9):
            history = bundle.keep(history, theme("Theme{}".format(index)))
        self.assertEqual(len(history), bundle.HISTORY_LIMIT)

    def test_a_history_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            bundle.keep("Night", THEME)

    def test_a_broken_theme_is_not_kept(self):
        with self.assertRaises(ValueError):
            bundle.keep([], theme(accent="blue"))


class RollbackTests(unittest.TestCase):
    def test_going_back_returns_the_earlier_theme(self):
        history = bundle.keep([bundle.validate(theme("Day"))], theme("Night"))
        result = bundle.rollback(history)
        self.assertEqual(result["state"], bundle.OK)
        self.assertEqual(result["theme"]["name"], "Day")

    def test_going_back_with_nothing_behind_is_refused(self):
        self.assertEqual(bundle.rollback([bundle.validate(THEME)])["state"], bundle.REFUSED)

    def test_an_empty_history_cannot_go_back(self):
        self.assertEqual(bundle.rollback([])["state"], bundle.REFUSED)

    def test_going_back_twice_returns_the_second_earlier_theme(self):
        history = [bundle.validate(theme("Night")), bundle.validate(theme("Day")),
                   bundle.validate(theme("Dusk"))]
        once = bundle.rollback(history)
        twice = bundle.rollback(once["history"])
        self.assertEqual(twice["theme"]["name"], "Dusk")

    def test_a_refusal_says_there_is_nothing_behind(self):
        self.assertIn("no earlier", bundle.rollback([bundle.validate(THEME)])["reason"])


class DescribeTests(unittest.TestCase):
    def test_a_good_import_is_reported(self):
        read = bundle.import_bundle(bundle.export_bundle(THEME))
        self.assertTrue(bundle.describe(read).startswith("Done:"))

    def test_a_bad_import_is_reported(self):
        self.assertTrue(bundle.describe(bundle.import_bundle("hello")).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            bundle.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
