"""Installed is not the same as available, and nothing runs by itself."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import developer_workspace as studio

HERE = ["text editor", "python3", "git", "unittest runner"]


class InventoryTests(unittest.TestCase):
    def test_every_tool_is_listed(self):
        self.assertEqual(len(studio.inventory(HERE)), len(studio.TOOLS))

    def test_an_installed_tool_says_so(self):
        found = {item["name"]: item["installed"] for item in studio.inventory(HERE)}
        self.assertTrue(found["python3"])

    def test_a_tool_that_is_not_here_says_so(self):
        found = {item["name"]: item["installed"] for item in studio.inventory(HERE)}
        self.assertFalse(found["container runtime"])

    def test_the_required_tools_are_marked_required(self):
        found = {item["name"]: item["optional"] for item in studio.inventory(HERE)}
        self.assertFalse(found["text editor"])

    def test_the_ide_is_optional(self):
        found = {item["name"]: item["optional"] for item in studio.inventory(HERE)}
        self.assertTrue(found["code editor (IDE)"])

    def test_the_installed_tools_are_the_ones_named(self):
        self.assertEqual(sorted(studio.available(studio.inventory(HERE))), sorted(HERE))

    def test_an_optional_tool_that_is_missing_is_offered(self):
        self.assertIn("code editor (IDE)", studio.offered(studio.inventory(HERE)))

    def test_an_installed_optional_tool_is_not_offered(self):
        listed = studio.inventory(HERE + ["code editor (IDE)"])
        self.assertNotIn("code editor (IDE)", studio.offered(listed))

    def test_a_required_tool_that_is_missing_is_named(self):
        self.assertEqual(studio.missing(studio.inventory(["text editor"])),
                         ["python3", "git", "unittest runner"])

    def test_nothing_missing_when_all_required_tools_are_here(self):
        self.assertEqual(studio.missing(studio.inventory(HERE)), [])

    def test_an_inventory_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            studio.available("python3")

    def test_an_entry_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            studio.available([{"installed": True}])

    def test_an_entry_without_a_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            studio.available([{"name": "python3", "installed": "yes"}])


class PlanRunTests(unittest.TestCase):
    def test_a_trusted_project_can_build_when_asked(self):
        result = studio.plan_run(studio.inventory(HERE), "python3", "build", "trusted", True)
        self.assertEqual(result["state"], studio.OK)

    def test_nothing_runs_without_being_asked(self):
        result = studio.plan_run(studio.inventory(HERE), "python3", "build", "trusted", False)
        self.assertEqual(result["state"], studio.REFUSED)
        self.assertIn("ask", result["reason"])

    def test_an_untrusted_project_does_not_run(self):
        result = studio.plan_run(studio.inventory(HERE), "python3", "build", "unknown", True)
        self.assertEqual(result["state"], studio.REFUSED)

    def test_a_downloaded_project_does_not_run(self):
        result = studio.plan_run(studio.inventory(HERE), "python3", "test", "downloaded", True)
        self.assertEqual(result["state"], studio.REFUSED)

    def test_an_optional_tool_that_is_not_installed_does_not_run(self):
        result = studio.plan_run(studio.inventory(HERE), "code editor (IDE)", "build", "trusted", True)
        self.assertEqual(result["state"], studio.REFUSED)
        self.assertIn("not installed", result["reason"])

    def test_an_optional_tool_that_is_installed_can_run(self):
        listed = studio.inventory(HERE + ["code editor (IDE)"])
        result = studio.plan_run(listed, "code editor (IDE)", "build", "trusted", True)
        self.assertEqual(result["state"], studio.OK)

    def test_a_required_tool_that_is_missing_does_not_run(self):
        result = studio.plan_run(studio.inventory(["text editor"]), "python3", "build", "trusted", True)
        self.assertEqual(result["state"], studio.REFUSED)

    def test_a_tool_the_studio_does_not_know_is_refused(self):
        result = studio.plan_run(studio.inventory(HERE), "make", "build", "trusted", True)
        self.assertEqual(result["state"], studio.REFUSED)

    def test_testing_is_a_different_action_from_building(self):
        result = studio.plan_run(studio.inventory(HERE), "unittest runner", "test", "trusted", True)
        self.assertEqual(result["action"], "test")

    def test_something_that_is_not_a_build_or_a_test_is_refused(self):
        with self.assertRaises(ValueError):
            studio.plan_run(studio.inventory(HERE), "python3", "deploy", "trusted", True)

    def test_a_trust_mark_nobody_defined_is_refused(self):
        with self.assertRaises(ValueError):
            studio.plan_run(studio.inventory(HERE), "python3", "build", "maybe", True)

    def test_asking_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            studio.plan_run(studio.inventory(HERE), "python3", "build", "trusted", "yes")


class OpenTests(unittest.TestCase):
    def test_opening_a_trusted_project_runs_nothing(self):
        self.assertFalse(studio.on_open("trusted")["ran"])

    def test_opening_an_unknown_project_runs_nothing(self):
        self.assertFalse(studio.on_open("unknown")["ran"])

    def test_a_trust_mark_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            studio.on_open(True)


class DescribeTests(unittest.TestCase):
    def test_a_run_is_reported(self):
        result = studio.plan_run(studio.inventory(HERE), "python3", "build", "trusted", True)
        self.assertTrue(studio.describe(result).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        result = studio.plan_run(studio.inventory(HERE), "python3", "build", "unknown", True)
        self.assertTrue(studio.describe(result).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            studio.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
