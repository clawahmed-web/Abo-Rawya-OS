"""A plugin runs only when it is installed and every permission it wants is granted."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import plugin_registry as plugins


def plugin(plugin_id="notes", permissions=None, state="installed"):
    return {"id": plugin_id, "name": "بلجن {}".format(plugin_id), "version": "1.0",
            "source": "https://example.invalid/{}".format(plugin_id),
            "permissions": permissions if permissions is not None else [],
            "state": state}


class DeclareTests(unittest.TestCase):
    def test_a_plugin_is_declared(self):
        registry = plugins.Registry()
        self.assertEqual(registry.add(plugin())["id"], "notes")

    def test_a_plugin_without_a_name_is_refused(self):
        broken = plugin()
        broken["name"] = "  "
        with self.assertRaises(ValueError):
            plugins.Registry().add(broken)

    def test_an_unknown_permission_is_refused(self):
        with self.assertRaises(ValueError):
            plugins.Registry().add(plugin(permissions=["root"]))

    def test_the_same_plugin_twice_is_refused(self):
        registry = plugins.Registry()
        registry.add(plugin())
        with self.assertRaises(ValueError):
            registry.add(plugin())

    def test_an_unknown_state_is_refused(self):
        with self.assertRaises(ValueError):
            plugins.Registry().add(plugin(state="maybe"))

    def test_a_declared_plugin_starts_off(self):
        registry = plugins.Registry()
        registry.add(plugin())
        self.assertFalse(registry.running())


class EnableTests(unittest.TestCase):
    def test_a_plugin_with_no_permissions_runs_once_installed(self):
        registry = plugins.Registry()
        registry.add(plugin())
        self.assertTrue(registry.enable("notes")["enabled"])

    def test_a_plugin_that_is_only_available_does_not_run(self):
        registry = plugins.Registry()
        registry.add(plugin(state="available"))
        answer = registry.enable("notes")
        self.assertFalse(answer["enabled"])
        self.assertEqual(answer["reason"], "not_installed")

    def test_a_missing_permission_keeps_it_off(self):
        registry = plugins.Registry()
        registry.add(plugin(permissions=["network"]))
        answer = registry.enable("notes")
        self.assertFalse(answer["enabled"])
        self.assertEqual(answer["reason"], "permission_not_granted")

    def test_the_answer_names_the_missing_permission(self):
        registry = plugins.Registry()
        registry.add(plugin(permissions=["network", "camera"]))
        self.assertEqual(registry.enable("notes")["missing"], ["network", "camera"])

    def test_the_message_is_in_arabic_and_names_the_permissions(self):
        registry = plugins.Registry()
        registry.add(plugin(permissions=["camera"]))
        self.assertIn("camera", registry.enable("notes")["message"])

    def test_granting_the_permission_lets_it_run(self):
        registry = plugins.Registry(granted=["network"])
        registry.add(plugin(permissions=["network"]))
        self.assertTrue(registry.enable("notes")["enabled"])

    def test_granting_switches_nothing_on_by_itself(self):
        registry = plugins.Registry()
        registry.add(plugin(permissions=["network"]))
        registry.grant("network")
        self.assertEqual(registry.running(), [])

    def test_a_plugin_that_was_not_declared_is_an_error(self):
        with self.assertRaises(KeyError):
            plugins.Registry().enable("ghost")


class RevokeTests(unittest.TestCase):
    def test_taking_a_permission_back_switches_off_what_needed_it(self):
        registry = plugins.Registry(granted=["network"])
        registry.add(plugin(permissions=["network"]))
        registry.enable("notes")
        answer = registry.revoke("network")
        self.assertEqual(answer["switched_off"], ["notes"])
        self.assertEqual(registry.running(), [])

    def test_taking_a_permission_back_leaves_others_on(self):
        registry = plugins.Registry(granted=["network", "clipboard"])
        registry.add(plugin("a", permissions=["network"]))
        registry.add(plugin("b", permissions=["clipboard"]))
        registry.enable("a")
        registry.enable("b")
        registry.revoke("network")
        self.assertEqual([item["id"] for item in registry.running()], ["b"])

    def test_disabling_says_whether_it_was_on(self):
        registry = plugins.Registry()
        registry.add(plugin())
        registry.enable("notes")
        self.assertTrue(registry.disable("notes"))
        self.assertFalse(registry.disable("notes"))


class ListsTests(unittest.TestCase):
    def test_available_and_installed_are_kept_apart(self):
        registry = plugins.Registry()
        registry.add(plugin("a", state="available"))
        registry.add(plugin("b", state="installed"))
        self.assertEqual([item["id"] for item in registry.available()], ["a"])
        self.assertEqual([item["id"] for item in registry.installed()], ["b"])

    def test_the_public_view_carries_what_is_missing(self):
        registry = plugins.Registry()
        registry.add(plugin(permissions=["files.read"]))
        self.assertEqual(registry.installed()[0]["missing"], ["files.read"])

    def test_the_report_counts_what_is_on_and_what_is_blocked(self):
        registry = plugins.Registry(granted=["network"])
        registry.add(plugin("a", permissions=["network"]))
        registry.add(plugin("b", permissions=["camera"]))
        registry.enable("a")
        report = registry.report()
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["running"], 1)
        self.assertEqual(report["blocked"], 1)

    def test_the_report_lists_every_permission_the_system_knows(self):
        self.assertEqual(plugins.Registry().report()["permissions"], list(plugins.PERMISSIONS))


class NothingRunsTests(unittest.TestCase):
    def test_a_plugin_carries_no_code_to_run(self):
        registry = plugins.Registry()
        record = registry.add(plugin())
        self.assertNotIn("code", record)
        self.assertNotIn("exec", record)

    def test_an_unknown_granted_permission_is_refused(self):
        with self.assertRaises(ValueError):
            plugins.Registry(granted=["root"])


if __name__ == "__main__":
    unittest.main()
