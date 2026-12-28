"""Each place gets one launcher, and the shortcut file points the keys at them."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import shortcut_install as install
from shortcut_map import ACTIONS, DEFAULTS, DESIGN, FILES, MASCOT_STUDIO, RUNTIME, WORKSPACE


class EntryTests(unittest.TestCase):
    def test_every_place_has_a_launcher_name(self):
        names = [install.entry_name(action) for action in ACTIONS]
        self.assertEqual(len(set(names)), len(ACTIONS))

    def test_a_launcher_name_ends_with_desktop(self):
        self.assertTrue(install.entry_name(WORKSPACE).endswith(".desktop"))

    def test_a_launcher_carries_its_command(self):
        text = install.desktop_entry(WORKSPACE)
        self.assertIn("Exec={}".format(install.COMMANDS[WORKSPACE]), text)

    def test_a_launcher_is_an_application_entry(self):
        text = install.desktop_entry(FILES)
        self.assertTrue(text.startswith("[Desktop Entry]\n"))
        self.assertIn("Type=Application", text)
        self.assertIn("Terminal=false", text)

    def test_a_launcher_names_its_place_for_the_reader(self):
        text = install.desktop_entry(MASCOT_STUDIO)
        self.assertIn("Name=Abo Rawya Mascot Studio", text)

    def test_a_launcher_says_which_place_it_is(self):
        for action in ACTIONS:
            self.assertIn("X-Abo-Rawya-Place={}".format(action),
                          install.desktop_entry(action))

    def test_a_launcher_ends_with_one_newline(self):
        text = install.desktop_entry(RUNTIME)
        self.assertTrue(text.endswith("\n"))
        self.assertFalse(text.endswith("\n\n"))

    def test_an_unknown_place_has_no_launcher(self):
        with self.assertRaises(ValueError):
            install.desktop_entry("teleport")

    def test_every_place_gets_an_entry(self):
        entries = install.desktop_entries()
        self.assertEqual(len(entries), len(ACTIONS))
        for action in ACTIONS:
            self.assertIn(install.entry_name(action), entries)


class ConfigTests(unittest.TestCase):
    def test_the_config_holds_one_section_per_place(self):
        text = install.shortcut_config({})
        for action in ACTIONS:
            self.assertIn("[services][{}]".format(install.entry_name(action)), text)

    def test_the_config_carries_the_default_keys(self):
        text = install.shortcut_config({})
        for action in ACTIONS:
            self.assertIn("{}=".format(DEFAULTS[action]), text)

    def test_a_changed_key_reaches_the_config(self):
        text = install.shortcut_config({DESIGN: "Super+Shift+D"})
        self.assertIn("Super+Shift+D=", text)
        self.assertNotIn("{}=Abo Rawya Design Studio".format(DEFAULTS[DESIGN]), text)

    def test_a_place_keeps_its_key_in_the_config(self):
        self.assertEqual(install.key_for({FILES: "Ctrl+Alt+F"}, FILES), "Ctrl+Alt+F")

    def test_a_missing_table_falls_back_to_the_defaults(self):
        self.assertEqual(install.key_for({}, WORKSPACE), DEFAULTS[WORKSPACE])

    def test_an_unknown_place_has_no_key(self):
        with self.assertRaises(ValueError):
            install.key_for({}, "teleport")

    def test_the_config_ends_with_one_newline(self):
        text = install.shortcut_config({})
        self.assertTrue(text.endswith("\n"))
        self.assertFalse(text.endswith("\n\n"))

    def test_the_config_has_no_blank_line_at_the_end(self):
        self.assertFalse(install.shortcut_config({}).rstrip("\n").endswith("\n"))


class PlanTests(unittest.TestCase):
    def test_a_clean_table_plans_every_file(self):
        result = install.plan({})
        self.assertEqual(result["state"], install.OK)
        self.assertEqual(len(result["files"]), len(ACTIONS) + 1)

    def test_the_plan_holds_the_shortcut_file(self):
        result = install.plan({})
        self.assertIn("etc/skel/.config/kglobalshortcutsrc", result["files"])

    def test_the_plan_holds_one_entry_per_place(self):
        result = install.plan({})
        entries = [name for name in result["files"] if name.endswith(".desktop")]
        self.assertEqual(len(entries), len(ACTIONS))

    def test_two_places_on_one_key_are_refused(self):
        result = install.plan({RUNTIME: DEFAULTS[WORKSPACE]})
        self.assertEqual(result["state"], install.REFUSED)
        self.assertEqual(result["files"], {})

    def test_a_refusal_names_the_shared_key(self):
        result = install.plan({RUNTIME: DEFAULTS[WORKSPACE]})
        self.assertIn(DEFAULTS[WORKSPACE], result["reason"])

    def test_a_refusal_says_nothing_was_installed(self):
        result = install.plan({RUNTIME: DEFAULTS[WORKSPACE]})
        self.assertTrue(install.describe(result).startswith("Not installed:"))

    def test_a_clean_plan_says_it_is_ready(self):
        self.assertTrue(install.describe(install.plan({})).startswith("Ready:"))

    def test_describe_refuses_a_foreign_result(self):
        with self.assertRaises(ValueError):
            install.describe({"state": "maybe"})

    def test_the_plan_keeps_the_table_it_was_given(self):
        result = install.plan({DESIGN: "Super+Shift+D"})
        self.assertEqual(result["bindings"][DESIGN], "Super+Shift+D")

    def test_the_plan_reports_how_many_places_it_covers(self):
        self.assertIn(str(len(ACTIONS)), install.plan({})["reason"])


if __name__ == "__main__":
    unittest.main()
