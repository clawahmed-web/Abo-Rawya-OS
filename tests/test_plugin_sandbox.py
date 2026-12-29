"""A plugin touches only what it declared, inside the roots the owner allowed."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import plugin_sandbox


def plugin(plugin_id="notes", permissions=None, enabled=True):
    return {"id": plugin_id, "enabled": enabled,
            "permissions": permissions if permissions is not None else []}


class RootTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.root = os.path.join(self.folder, "allowed")
        os.makedirs(self.root)
        self.box = plugin_sandbox.Sandbox([self.root])

    def test_a_sandbox_needs_a_root(self):
        with self.assertRaises(ValueError):
            plugin_sandbox.Sandbox([])

    def test_the_root_is_stored_resolved(self):
        self.assertTrue(self.box.roots[0].endswith("allowed"))

    def test_a_file_inside_the_root_is_allowed(self):
        path = os.path.join(self.root, "notes.txt")
        Path(path).write_text("x", encoding="utf-8")
        answer = self.box.check(plugin(permissions=["files.read"]), "read", path=path)
        self.assertTrue(answer["allowed"])

    def test_a_file_outside_the_root_is_refused(self):
        path = os.path.join(self.folder, "outside.txt")
        Path(path).write_text("x", encoding="utf-8")
        answer = self.box.check(plugin(permissions=["files.read"]), "read", path=path)
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["reason"], "outside_root")

    def test_the_refusal_is_in_arabic(self):
        answer = self.box.check(plugin(permissions=["files.read"]), "read",
                                path=os.path.join(self.folder, "x.txt"))
        self.assertIn("برّه", answer["message"])

    def test_a_path_that_climbs_out_with_dots_is_refused(self):
        inside = os.path.join(self.root, "..", "secret.txt")
        answer = self.box.check(plugin(permissions=["files.read"]), "read", path=inside)
        self.assertEqual(answer["reason"], "outside_root")

    def test_a_symlink_that_leaves_the_root_is_refused(self):
        outside = os.path.join(self.folder, "outside.txt")
        Path(outside).write_text("x", encoding="utf-8")
        link = os.path.join(self.root, "link.txt")
        os.symlink(outside, link)
        answer = self.box.check(plugin(permissions=["files.read"]), "read", path=link)
        self.assertEqual(answer["reason"], "outside_root")

    def test_writing_needs_the_write_permission(self):
        path = os.path.join(self.root, "new.txt")
        answer = self.box.check(plugin(permissions=["files.read"]), "write", path=path)
        self.assertEqual(answer["reason"], "no_permission")

    def test_an_empty_path_is_refused(self):
        answer = self.box.check(plugin(permissions=["files.read"]), "read", path="  ")
        self.assertEqual(answer["reason"], "bad_path")


class GateTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.box = plugin_sandbox.Sandbox([self.folder])

    def test_a_plugin_that_is_off_gets_nothing(self):
        answer = self.box.check(plugin(permissions=["files.read"], enabled=False),
                                "read", path=os.path.join(self.folder, "a.txt"))
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["reason"], "not_enabled")

    def test_a_plugin_without_the_permission_gets_nothing(self):
        answer = self.box.check(plugin(), "read", path=os.path.join(self.folder, "a.txt"))
        self.assertEqual(answer["reason"], "no_permission")

    def test_an_unknown_action_is_refused(self):
        answer = self.box.check(plugin(permissions=["files.read"]), "camera")
        self.assertEqual(answer["reason"], "unknown_action")

    def test_a_plugin_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            self.box.check("notes", "read", path=os.path.join(self.folder, "a.txt"))


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.box = plugin_sandbox.Sandbox([tempfile.mkdtemp()])

    def test_a_host_is_allowed_with_the_permission(self):
        answer = self.box.check(plugin(permissions=["network"]), "network", host="example.com")
        self.assertTrue(answer["allowed"])

    def test_a_host_without_the_permission_is_refused(self):
        answer = self.box.check(plugin(), "network", host="example.com")
        self.assertEqual(answer["reason"], "no_permission")

    def test_a_url_is_not_a_host(self):
        answer = self.box.check(plugin(permissions=["network"]), "network",
                                host="https://example.com/x")
        self.assertEqual(answer["reason"], "bad_host")

    def test_an_empty_host_is_refused(self):
        answer = self.box.check(plugin(permissions=["network"]), "network", host=" ")
        self.assertEqual(answer["reason"], "bad_host")

    def test_a_host_with_credentials_in_it_is_refused(self):
        answer = self.box.check(plugin(permissions=["network"]), "network",
                                host="user@example.com")
        self.assertEqual(answer["reason"], "bad_host")


class ClipboardTests(unittest.TestCase):
    def setUp(self):
        self.box = plugin_sandbox.Sandbox([tempfile.mkdtemp()])

    def test_the_clipboard_needs_its_permission(self):
        self.assertTrue(self.box.check(plugin(permissions=["clipboard"]), "clipboard")["allowed"])

    def test_without_it_the_clipboard_is_closed(self):
        answer = self.box.check(plugin(), "clipboard")
        self.assertEqual(answer["reason"], "no_permission")


class LogTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.box = plugin_sandbox.Sandbox([self.folder])

    def test_every_answer_is_recorded(self):
        self.box.check(plugin(permissions=["files.read"]), "read",
                       path=os.path.join(self.folder, "a.txt"))
        self.assertEqual(len(self.box.log), 1)

    def test_the_report_counts_the_refusals(self):
        self.box.check(plugin(), "read", path=os.path.join(self.folder, "a.txt"))
        self.box.check(plugin(permissions=["files.read"]), "read",
                       path=os.path.join(self.folder, "a.txt"))
        report = self.box.report()
        self.assertEqual(report["asks"], 2)
        self.assertEqual(report["refused"], 1)

    def test_the_report_names_the_reason(self):
        self.box.check(plugin(), "read", path=os.path.join(self.folder, "a.txt"))
        self.assertEqual(self.box.report()["reasons"]["no_permission"], 1)

    def test_nothing_is_opened_by_a_check(self):
        target = os.path.join(self.folder, "a.txt")
        self.box.check(plugin(permissions=["files.write"]), "write", path=target)
        self.assertFalse(os.path.exists(target))


if __name__ == "__main__":
    unittest.main()
