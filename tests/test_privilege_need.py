"""Administrator work is never done as the system user, and nothing is guessed."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import privilege_need as need  # noqa: E402


class NeedTests(unittest.TestCase):
    def test_installing_a_package_needs_the_administrator(self):
        self.assertEqual(need.need("install_package")["needs"], need.ADMIN)

    def test_writing_a_disk_needs_the_administrator(self):
        self.assertEqual(need.need("write_disk")["needs"], need.ADMIN)

    def test_changing_a_machine_setting_needs_the_administrator(self):
        self.assertEqual(need.need("change_system_setting")["needs"], need.ADMIN)

    def test_managing_a_service_needs_the_administrator(self):
        self.assertEqual(need.need("manage_service")["needs"], need.ADMIN)

    def test_installing_a_driver_needs_the_administrator(self):
        self.assertEqual(need.need("install_driver")["needs"], need.ADMIN)

    def test_mounting_a_share_needs_the_administrator(self):
        self.assertEqual(need.need("mount_share")["needs"], need.ADMIN)

    def test_changing_the_owners_own_setting_is_his(self):
        self.assertEqual(need.need("change_own_setting")["needs"], need.USER)

    def test_moving_his_own_file_is_his(self):
        self.assertEqual(need.need("move_own_file")["needs"], need.USER)

    def test_reading_a_log_is_his(self):
        self.assertEqual(need.need("read_log")["needs"], need.USER)

    def test_running_a_vm_is_his(self):
        self.assertEqual(need.need("run_vm")["needs"], need.USER)

    def test_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            need.need("format_everything")

    def test_an_empty_action_is_refused(self):
        with self.assertRaises(ValueError):
            need.need("  ")


class CheckTests(unittest.TestCase):
    def test_the_system_user_may_not_install(self):
        self.assertFalse(need.check("install_package", need.USER)["allowed"])

    def test_the_administrator_may_install(self):
        self.assertTrue(need.check("install_package", need.ADMIN)["allowed"])

    def test_the_system_user_may_change_his_own_setting(self):
        self.assertTrue(need.check("change_own_setting", need.USER)["allowed"])

    def test_the_administrator_may_change_the_owners_setting(self):
        self.assertTrue(need.check("change_own_setting", need.ADMIN)["allowed"])

    def test_the_refusal_names_the_administrator(self):
        self.assertIn("المدير", need.check("write_disk", need.USER)["reason"])

    def test_the_answer_names_the_identity_that_asked(self):
        self.assertEqual(need.check("write_disk", need.USER)["identity"], need.USER)

    def test_the_answer_names_what_the_action_needs(self):
        self.assertEqual(need.check("write_disk", need.USER)["needs"], need.ADMIN)

    def test_an_unknown_identity_is_refused(self):
        with self.assertRaises(ValueError):
            need.check("write_disk", "root")

    def test_an_unknown_action_is_refused_here_too(self):
        with self.assertRaises(ValueError):
            need.check("format_everything", need.ADMIN)


class TableTests(unittest.TestCase):
    def test_every_action_has_one_owner(self):
        for action, owner in need.NEEDS.items():
            self.assertIn(owner, need.IDENTITIES, action)

    def test_the_admin_only_list_is_the_admin_work(self):
        expected = {name for name, owner in need.NEEDS.items() if owner == need.ADMIN}
        self.assertEqual(set(need.admin_only()), expected)

    def test_no_admin_action_is_also_listed_as_the_users(self):
        for action in need.admin_only():
            self.assertEqual(need.NEEDS[action], need.ADMIN, action)


class DescribeTests(unittest.TestCase):
    def test_an_allowed_answer_has_a_line(self):
        self.assertIn("install_package",
                      need.describe(need.check("install_package", need.ADMIN)))

    def test_a_description_needs_an_answer(self):
        with self.assertRaises(ValueError):
            need.describe({})


if __name__ == "__main__":
    unittest.main()
