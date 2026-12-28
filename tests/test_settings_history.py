"""Settings must be checked, reversible, and saved in one step."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from settings_history import (MAX_HISTORY, OK, REFUSED, change, describe, reset, save_steps,
                              undo)

BASE = {"opacity": 90, "scale": 100, "shortcut": "Ctrl+Space"}


class ChangeTests(unittest.TestCase):
    def test_a_valid_change_is_applied_and_recorded(self):
        result = change(BASE, [], "opacity", 70)
        self.assertEqual(result["state"], OK)
        self.assertEqual(result["settings"]["opacity"], 70)
        self.assertEqual(result["entry"], {"key": "opacity", "from": 90, "to": 70})

    def test_the_old_settings_are_not_mutated(self):
        change(BASE, [], "opacity", 70)
        self.assertEqual(BASE["opacity"], 90)

    def test_a_value_outside_the_range_is_refused(self):
        with self.assertRaises(ValueError):
            change(BASE, [], "opacity", 10)
        with self.assertRaises(ValueError):
            change(BASE, [], "scale", 400)

    def test_a_fraction_is_refused(self):
        with self.assertRaises(ValueError):
            change(BASE, [], "opacity", 70.5)

    def test_the_same_value_is_not_a_change(self):
        result = change(BASE, [], "opacity", 90)
        self.assertEqual(result["state"], REFUSED)
        self.assertIn("already", result["reason"])

    def test_an_unknown_key_is_refused_not_raised(self):
        result = change(BASE, [], "theme", "dark")
        self.assertEqual(result["state"], REFUSED)
        self.assertIn("not a setting", result["reason"])

    def test_a_shortcut_is_trimmed_and_accepted(self):
        result = change(BASE, [], "shortcut", "  Alt+Shift  ")
        self.assertEqual(result["settings"]["shortcut"], "Alt+Shift")

    def test_an_empty_shortcut_is_refused(self):
        with self.assertRaises(ValueError):
            change(BASE, [], "shortcut", "   ")

    def test_the_history_is_bounded(self):
        history = []
        settings = dict(BASE)
        for index in range(MAX_HISTORY + 5):
            settings["opacity"] = 20 + index
            history.append({"key": "opacity", "from": 90, "to": 20 + index})
        result = change(settings, history, "opacity", 99)
        self.assertEqual(len(result["history"]), MAX_HISTORY)

    def test_non_mapping_settings_are_refused(self):
        with self.assertRaises(ValueError):
            change(None, [], "opacity", 70)


class UndoTests(unittest.TestCase):
    def test_undo_returns_the_previous_value(self):
        first = change(BASE, [], "opacity", 70)
        back = undo(first["settings"], first["history"])
        self.assertEqual(back["state"], OK)
        self.assertEqual(back["settings"]["opacity"], 90)
        self.assertEqual(back["history"], [])

    def test_undo_of_a_new_key_removes_it(self):
        result = change({"scale": 100}, [], "opacity", 80)
        back = undo(result["settings"], result["history"])
        self.assertNotIn("opacity", back["settings"])

    def test_undo_with_no_history_is_refused(self):
        result = undo(BASE, [])
        self.assertEqual(result["state"], REFUSED)
        self.assertEqual(result["settings"], BASE)

    def test_undo_twice_walks_back_two_steps(self):
        first = change(BASE, [], "opacity", 70)
        second = change(first["settings"], first["history"], "opacity", 50)
        back = undo(second["settings"], second["history"])
        back_again = undo(back["settings"], back["history"])
        self.assertEqual(back_again["settings"]["opacity"], 90)

    def test_a_foreign_history_entry_is_refused(self):
        with self.assertRaises(ValueError):
            undo(BASE, ["opacity"])


class ResetTests(unittest.TestCase):
    def test_reset_restores_defaults_and_keeps_the_way_back(self):
        result = reset({"opacity": 40}, {"opacity": 90})
        self.assertEqual(result["settings"], {"opacity": 90})
        self.assertEqual(result["entry"]["from"], {"opacity": 40})

    def test_reset_when_already_default_is_refused(self):
        self.assertEqual(reset({"opacity": 90}, {"opacity": 90})["state"], REFUSED)


class SaveTests(unittest.TestCase):
    def test_the_steps_are_ordered_and_name_one_temporary_file(self):
        plan = save_steps("/home/owner/.config/abo-rawya", "settings.json", "{}")
        self.assertEqual(len(plan["steps"]), 4)
        self.assertIn("rename", plan["steps"][2])
        self.assertEqual(plan["target"], "/home/owner/.config/abo-rawya/settings.json")
        self.assertTrue(plan["temporary"].endswith("settings.json.new"))

    def test_a_relative_folder_is_refused(self):
        with self.assertRaises(ValueError):
            save_steps("config", "settings.json", "{}")

    def test_a_name_with_a_slash_is_refused(self):
        with self.assertRaises(ValueError):
            save_steps("/home/owner/.config", "../settings.json", "{}")

    def test_a_non_text_payload_is_refused(self):
        with self.assertRaises(ValueError):
            save_steps("/home/owner/.config", "settings.json", {"a": 1})


class DescribeTests(unittest.TestCase):
    def test_ok_sentence(self):
        self.assertTrue(describe(change(BASE, [], "opacity", 70)).startswith("Done"))

    def test_refused_sentence(self):
        self.assertTrue(describe(undo(BASE, [])).startswith("Nothing changed"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "fine"})


if __name__ == "__main__":
    unittest.main()
