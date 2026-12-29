"""Resetting an app's data: only its own folder, only to the trash, only with a yes."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import app_data_reset


class Recorder(object):
    def __init__(self):
        self.calls = []

    def __call__(self, path):
        self.calls.append(path)


def planned(files=None, grants=None):
    return app_data_reset.plan(
        "notes", "notes", files if files is not None else {"a.txt": 3}, grants or {}
    )


class InventoryTests(unittest.TestCase):
    def test_a_folder_lists_its_files_in_order(self):
        rows = app_data_reset.inventory("notes", {"b.txt": 2, "a.txt": 1})
        self.assertEqual([row["path"] for row in rows], ["a.txt", "b.txt"])

    def test_a_nested_path_is_kept_relative(self):
        rows = app_data_reset.inventory("notes", {"sub/dir/a.txt": 1})
        self.assertEqual(rows[0]["path"], "sub/dir/a.txt")

    def test_an_absolute_path_is_refused(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"/etc/passwd": 1})

    def test_a_path_that_steps_up_is_refused(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"../other/a.txt": 1})

    def test_a_path_that_steps_up_in_the_middle_is_refused(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"sub/../../other/a.txt": 1})

    def test_a_windows_style_absolute_path_is_refused(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"C:/Windows/a.txt": 1})

    def test_a_backslash_path_is_read_as_a_folder_separator(self):
        rows = app_data_reset.inventory("notes", {"sub\\a.txt": 1})
        self.assertEqual(rows[0]["path"], "sub/a.txt")

    def test_the_folder_itself_is_not_a_file(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"notes": 1})

    def test_an_empty_path_is_refused(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"  ": 1})

    def test_a_size_must_be_a_whole_number(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", {"a.txt": -1})

    def test_a_file_list_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            app_data_reset.inventory("notes", ["a.txt"])


class PermissionTests(unittest.TestCase):
    def test_permissions_come_back_sorted(self):
        self.assertEqual(app_data_reset.permissions_of({"notes": ["net", "files"]}, "notes"), ["files", "net"])

    def test_an_app_with_no_permissions_holds_none(self):
        self.assertEqual(app_data_reset.permissions_of({}, "notes"), [])

    def test_revoking_leaves_the_other_apps_alone(self):
        remaining = app_data_reset.revoke({"notes": ["files"], "other": ["net"]}, "notes")
        self.assertEqual(remaining, {"other": ["net"]})

    def test_revoking_an_app_that_holds_nothing_changes_nothing(self):
        grants = {"other": ["net"]}
        self.assertEqual(app_data_reset.revoke(grants, "notes"), {"other": ["net"]})

    def test_grants_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            app_data_reset.revoke(["notes"], "notes")


class PlanTests(unittest.TestCase):
    def test_a_plan_totals_the_sizes(self):
        self.assertEqual(planned({"a.txt": 3, "b.txt": 4})["total_bytes"], 7)

    def test_a_plan_never_counts_a_delete(self):
        self.assertEqual(planned({"a.txt": 3})["deletes"], 0)

    def test_a_plan_only_moves_to_the_trash(self):
        actions = planned({"a.txt": 3})["actions"]
        self.assertEqual(actions, [{"action": "trash", "path": "a.txt"}])

    def test_a_plan_carries_the_permissions(self):
        self.assertEqual(planned(grants={"notes": ["files"]})["permissions"], ["files"])

    def test_a_plan_names_the_app(self):
        self.assertEqual(planned()["app"], "notes")

    def test_an_empty_app_id_is_refused(self):
        with self.assertRaises(ValueError):
            app_data_reset.plan("  ", "notes", {})


class RunTests(unittest.TestCase):
    def test_no_consent_means_nothing_moves(self):
        trash = Recorder()
        with self.assertRaises(PermissionError):
            app_data_reset.run(planned(), False, trash)
        self.assertEqual(trash.calls, [])

    def test_a_truthy_string_is_not_consent(self):
        trash = Recorder()
        with self.assertRaises(PermissionError):
            app_data_reset.run(planned(), "yes", trash)
        self.assertEqual(trash.calls, [])

    def test_consent_moves_every_file_to_the_trash(self):
        trash = Recorder()
        report = app_data_reset.run(planned({"a.txt": 3, "b.txt": 4}), True, trash)
        self.assertEqual(trash.calls, ["a.txt", "b.txt"])
        self.assertEqual(report["trashed"], 2)

    def test_a_run_reports_no_delete(self):
        report = app_data_reset.run(planned(), True, Recorder())
        self.assertEqual(report["deletes"], 0)

    def test_a_run_writes_one_line_for_the_log(self):
        report = app_data_reset.run(planned({"a.txt": 3}), True, Recorder())
        self.assertIn("notes", report["log"])
        self.assertIn("nothing deleted", report["log"])

    def test_a_trash_mover_is_required(self):
        with self.assertRaises(ValueError):
            app_data_reset.run(planned(), True, None)

    def test_a_plan_with_another_action_is_refused(self):
        bad = {"app": "notes", "actions": [{"action": "delete", "path": "a.txt"}]}
        with self.assertRaises(ValueError):
            app_data_reset.run(bad, True, Recorder())


if __name__ == "__main__":
    unittest.main()
