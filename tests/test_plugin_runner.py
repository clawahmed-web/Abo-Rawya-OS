"""What it takes to run a plugin, worked out before anything runs."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import plugin_runner as runner


def manifest(**kwargs):
    base = {"id": "notes", "name": "دفتر ملاحظات", "version": "1.0",
            "source": "https://example.invalid/notes", "permissions": [],
            "state": "installed"}
    base.update(kwargs)
    return base


class ContractTests(unittest.TestCase):
    def test_a_plain_manifest_passes(self):
        self.assertEqual(runner.validate(manifest())["id"], "notes")

    def test_the_name_comes_back(self):
        self.assertEqual(runner.validate(manifest())["name"], "دفتر ملاحظات")

    def test_the_permissions_come_back_deduplicated(self):
        clean = runner.validate(manifest(permissions=["network", "network"]))
        self.assertEqual(clean["permissions"], ["network"])

    def test_no_permissions_is_allowed(self):
        self.assertEqual(runner.validate(manifest(permissions=[]))["permissions"], [])

    def test_an_id_with_a_space_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(id="my notes"))

    def test_an_id_with_capitals_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(id="Notes"))

    def test_an_empty_id_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(id=""))

    def test_a_missing_name_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(name=""))

    def test_a_missing_version_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(version=""))

    def test_a_plain_http_source_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(source="http://example.invalid/x"))

    def test_a_permission_not_on_the_list_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(permissions=["files.delete"]))

    def test_permissions_that_are_not_a_list_are_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(permissions="network"))

    def test_a_state_that_is_neither_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(manifest(state="running"))

    def test_a_manifest_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            runner.validate(["notes"])


class RunTests(unittest.TestCase):
    def test_an_installed_plugin_with_no_permissions_runs(self):
        self.assertTrue(runner.plan(manifest())["run"])

    def test_an_installed_plugin_with_its_permissions_runs(self):
        answer = runner.plan(manifest(permissions=["network"]), granted=["network"])
        self.assertTrue(answer["run"])

    def test_the_steps_are_in_order(self):
        answer = runner.plan(manifest(permissions=["network"]), granted=["network"])
        self.assertEqual([step["step"] for step in answer["steps"]],
                         ["load", "start", "serve", "stop"])

    def test_the_start_step_carries_the_permissions(self):
        answer = runner.plan(manifest(permissions=["network"]), granted=["network"])
        start = [step for step in answer["steps"] if step["step"] == "start"][0]
        self.assertEqual(start["needs"], ["network"])

    def test_every_step_carries_a_gate(self):
        answer = runner.plan(manifest())
        self.assertTrue(all(step["gate"] for step in answer["steps"]))

    def test_a_refused_plugin_has_no_steps(self):
        self.assertEqual(runner.plan(manifest(state="available"))["steps"], [])


class RefusedRunTests(unittest.TestCase):
    def test_an_available_plugin_does_not_run(self):
        answer = runner.plan(manifest(state="available"))
        self.assertFalse(answer["run"])
        self.assertEqual(answer["reason"], runner.NOT_INSTALLED)

    def test_a_switched_off_plugin_does_not_run(self):
        answer = runner.plan(manifest(), enabled=False)
        self.assertFalse(answer["run"])
        self.assertEqual(answer["reason"], runner.NOT_ENABLED)

    def test_a_missing_permission_keeps_it_stopped(self):
        answer = runner.plan(manifest(permissions=["network"]), granted=[])
        self.assertFalse(answer["run"])

    def test_the_missing_permission_is_named(self):
        answer = runner.plan(manifest(permissions=["network", "clipboard"]), granted=["network"])
        self.assertEqual(answer["missing"], ["clipboard"])

    def test_the_reason_names_the_missing_permission(self):
        answer = runner.plan(manifest(permissions=["clipboard"]), granted=[])
        self.assertIn("clipboard", answer["reason"])

    def test_one_missing_permission_is_enough_to_stop(self):
        answer = runner.plan(manifest(permissions=["network", "camera"]), granted=["network"])
        self.assertFalse(answer["run"])

    def test_the_state_is_refused(self):
        self.assertEqual(runner.plan(manifest(state="available"))["state"], runner.REFUSED)

    def test_a_grant_that_is_not_on_the_list_is_refused(self):
        with self.assertRaises(ValueError):
            runner.plan(manifest(), granted=["files.delete"])

    def test_an_enabled_that_is_not_a_bool_is_refused(self):
        with self.assertRaises(ValueError):
            runner.plan(manifest(), enabled="yes")


class LineTests(unittest.TestCase):
    def test_the_line_for_a_ready_plugin(self):
        self.assertEqual(runner.plan(manifest())["line"], "الإضافة جاهزة للتشغيل.")

    def test_the_line_for_a_switched_off_plugin(self):
        answer = runner.plan(manifest(), enabled=False)
        self.assertIn("مقفولة", answer["line"])

    def test_the_line_names_the_missing_permission(self):
        answer = runner.plan(manifest(permissions=["camera"]), granted=[])
        self.assertIn("camera", answer["line"])

    def test_a_reason_with_no_missing_still_reads(self):
        self.assertIn("متثبتة", runner.describe(False, [], runner.NOT_INSTALLED))

    def test_describe_does_not_repeat_the_missing_list(self):
        line = runner.describe(False, ["camera"], runner.MISSING.format("camera"))
        self.assertEqual(line.count("camera"), 1)


class SourceTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "plugin_runner.py").read_text(encoding="utf-8")
        for name in ("import os", "subprocess", "importlib", "socket", "open("):
            self.assertNotIn(name, source)

    def test_the_permission_list_matches_the_contract(self):
        doc = (LIB.parents[4] / "docs/PLUGIN_API.md").read_text(encoding="utf-8")
        for name in runner.PERMISSIONS:
            self.assertIn(name, doc)


if __name__ == "__main__":
    unittest.main()
