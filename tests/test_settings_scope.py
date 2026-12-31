"""Every setting has a scope, and the window may only write the owner's own."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import preferences  # noqa: E402
import settings_scope  # noqa: E402


class ScopeTests(unittest.TestCase):
    def test_the_mascot_size_is_the_owners_taste(self):
        self.assertEqual(settings_scope.scope_of("mascot_size"), settings_scope.USER)

    def test_the_interface_language_is_the_owners_own_choice(self):
        self.assertEqual(settings_scope.scope_of("interface_language"), settings_scope.USER)

    def test_the_install_modes_belong_to_the_machine(self):
        self.assertEqual(settings_scope.scope_of("installation_modes"), settings_scope.SYSTEM)

    def test_the_profile_history_belongs_to_a_vm_profile(self):
        self.assertEqual(settings_scope.scope_of("profile_history"), settings_scope.VM)

    def test_an_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            settings_scope.scope_of("root_password")

    def test_a_key_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            settings_scope.scope_of(None)

    def test_every_known_setting_has_a_scope(self):
        answer = settings_scope.audit()
        self.assertTrue(answer["complete"], answer["missing"])
        self.assertEqual(len(answer["rows"]), len(preferences.DEFAULTS))

    def test_the_audit_says_where_each_value_lives(self):
        row = next(r for r in settings_scope.audit()["rows"] if r["key"] == "installation_modes")
        self.assertEqual(row["where"], settings_scope.WHERE[settings_scope.SYSTEM])

    def test_an_audit_over_other_keys_reports_the_missing_ones(self):
        answer = settings_scope.audit(["mascot_size", "not_a_setting"])
        self.assertFalse(answer["complete"])
        self.assertEqual(answer["missing"], ["not_a_setting"])


class WriteTests(unittest.TestCase):
    def test_the_window_may_write_the_owners_own_setting(self):
        self.assertTrue(settings_scope.may_write("mascot_speed")["may_write"])

    def test_the_window_may_not_write_a_system_setting(self):
        answer = settings_scope.may_write("installation_modes")
        self.assertFalse(answer["may_write"])
        self.assertIn("إعداد نظام", answer["reason"])

    def test_the_window_may_not_write_a_vm_setting(self):
        answer = settings_scope.may_write("profile_revision")
        self.assertFalse(answer["may_write"])
        self.assertIn("جهاز افتراضي", answer["reason"])

    def test_the_refusals_name_every_key_that_needs_the_owner(self):
        found = settings_scope.refusals(["mascot_size", "installation_modes", "theme", "profile_history"])
        self.assertEqual([row["key"] for row in found], ["installation_modes", "profile_history"])

    def test_a_list_of_keys_is_required(self):
        with self.assertRaises(ValueError):
            settings_scope.refusals("interface_language")

    def test_describe_gives_back_the_reason(self):
        answer = settings_scope.may_write("installation_modes")
        self.assertEqual(settings_scope.describe(answer), answer["reason"])

    def test_describe_needs_an_answer(self):
        with self.assertRaises(ValueError):
            settings_scope.describe({"key": "theme"})


class SplitTests(unittest.TestCase):
    def test_the_owners_settings_are_the_ones_saved(self):
        divided = settings_scope.split({"mascot_size": 120, "interface_language": "ar"})
        self.assertEqual(divided["save"], {"mascot_size": 120, "interface_language": "ar"})
        self.assertEqual(divided["hand_over"], [])

    def test_a_machine_setting_is_handed_over_not_saved(self):
        divided = settings_scope.split({"mascot_size": 120, "installation_modes": ["kde"]})
        self.assertEqual(divided["save"], {"mascot_size": 120})
        self.assertEqual([row["key"] for row in divided["hand_over"]], ["installation_modes"])
        self.assertEqual(divided["hand_over"][0]["value"], ["kde"])

    def test_a_vm_setting_is_handed_over_too(self):
        divided = settings_scope.split({"profile_history": [{"revision": 2}]})
        self.assertEqual(divided["save"], {})
        self.assertEqual(divided["hand_over"][0]["scope"], settings_scope.VM)

    def test_an_unknown_setting_is_refused_before_anything_is_saved(self):
        with self.assertRaises(ValueError):
            settings_scope.split({"root_password": "x"})

    def test_a_batch_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            settings_scope.split(["mascot_size"])


class WindowTests(unittest.TestCase):
    def test_the_window_saves_through_the_split(self):
        source = (LIB / "settings.py").read_text(encoding="utf-8")
        self.assertIn("settings_scope.split(changes)", source)
        self.assertIn('p.update(divided["save"])', source)
        self.assertIn("divided[\"hand_over\"]", source)


if __name__ == "__main__":
    unittest.main()
