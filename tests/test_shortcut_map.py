"""One key must open one thing, and a conflict must be refused before it is saved."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from shortcut_map import (ACTIONS, DEFAULTS, FILES, OK, REFUSED, RUNTIME, WORKSPACE, clean,
                          conflicts, describe, rebind, resolve)


class CleanTests(unittest.TestCase):
    def test_a_missing_table_becomes_the_defaults(self):
        self.assertEqual(clean({}), DEFAULTS)

    def test_every_action_has_a_default(self):
        self.assertEqual(set(DEFAULTS), set(ACTIONS))

    def test_an_unknown_action_is_dropped(self):
        table = clean({"teleport": "Super+T"})
        self.assertNotIn("teleport", table)
        self.assertEqual(set(table), set(ACTIONS))

    def test_an_empty_key_falls_back_to_the_default(self):
        self.assertEqual(clean({FILES: "  "})[FILES], DEFAULTS[FILES])

    def test_a_non_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            clean(["Super+W"])


class ResolveTests(unittest.TestCase):
    def test_a_default_key_opens_its_action(self):
        self.assertEqual(resolve(DEFAULTS, "Super+W"), WORKSPACE)

    def test_an_unknown_key_opens_nothing(self):
        self.assertIsNone(resolve(DEFAULTS, "Ctrl+Q"))

    def test_spacing_around_the_key_does_not_matter(self):
        self.assertEqual(resolve(DEFAULTS, "  Super+R  "), RUNTIME)

    def test_an_empty_key_is_refused(self):
        with self.assertRaises(ValueError):
            resolve(DEFAULTS, "   ")


class ConflictTests(unittest.TestCase):
    def test_the_defaults_do_not_conflict(self):
        self.assertEqual(conflicts(DEFAULTS), [])

    def test_two_actions_on_one_key_are_reported(self):
        found = conflicts({FILES: "Super+W"})
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["key"], "Super+W")
        self.assertEqual(set(found[0]["actions"]), {WORKSPACE, FILES})


class RebindTests(unittest.TestCase):
    def test_a_free_key_is_accepted(self):
        result = rebind(DEFAULTS, FILES, "Super+E")
        self.assertEqual(result["state"], OK)
        self.assertEqual(result["bindings"][FILES], "Super+E")
        self.assertEqual(result["previous"], DEFAULTS[FILES])

    def test_a_taken_key_is_refused_and_names_the_holder(self):
        result = rebind(DEFAULTS, FILES, "Super+W")
        self.assertEqual(result["state"], REFUSED)
        self.assertEqual(result["holder"], WORKSPACE)
        self.assertEqual(result["bindings"][FILES], DEFAULTS[FILES])

    def test_the_same_key_on_the_same_action_is_not_a_change(self):
        result = rebind(DEFAULTS, FILES, DEFAULTS[FILES])
        self.assertEqual(result["state"], REFUSED)
        self.assertIn("already opens", result["reason"])

    def test_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            rebind(DEFAULTS, "teleport", "Super+T")

    def test_the_original_table_is_not_mutated(self):
        rebind(DEFAULTS, FILES, "Super+E")
        self.assertEqual(DEFAULTS[FILES], "Super+F")


class DescribeTests(unittest.TestCase):
    def test_ok_sentence(self):
        self.assertTrue(describe(rebind(DEFAULTS, FILES, "Super+E")).startswith("Done"))

    def test_refused_sentence(self):
        self.assertTrue(describe(rebind(DEFAULTS, FILES, "Super+W")).startswith("Nothing changed"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "sure"})


if __name__ == "__main__":
    unittest.main()
