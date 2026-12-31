"""The repairs the system is allowed to name, and what each one costs."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repair_catalog as catalog


class CatalogTests(unittest.TestCase):
    def test_the_catalog_names_five_repairs(self):
        self.assertEqual(len(catalog.catalog()), 5)

    def test_every_entry_carries_an_id(self):
        for entry in catalog.catalog():
            self.assertTrue(entry["id"])

    def test_every_entry_carries_an_arabic_name(self):
        for entry in catalog.catalog():
            self.assertTrue(entry["name"])

    def test_every_entry_carries_a_risk_label(self):
        for entry in catalog.catalog():
            self.assertIn(entry["risk"], catalog.RISKS)

    def test_every_entry_says_why_it_is_risky(self):
        for entry in catalog.catalog():
            self.assertTrue(entry["why"])

    def test_every_entry_says_what_it_touches(self):
        for entry in catalog.catalog():
            self.assertTrue(entry["touches"])

    def test_every_entry_names_its_parameters(self):
        for entry in catalog.catalog():
            self.assertTrue(entry["params"])

    def test_the_catalog_returns_copies(self):
        first = catalog.catalog()
        first[0]["risk"] = "ناقص"
        self.assertNotEqual(catalog.catalog()[0]["risk"], "ناقص")

    def test_the_order_is_stable(self):
        self.assertEqual([entry["id"] for entry in catalog.catalog()],
                         [entry["id"] for entry in catalog.catalog()])


class LookupTests(unittest.TestCase):
    def test_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            catalog.get("format_disk")

    def test_an_unknown_action_is_not_allowed(self):
        self.assertFalse(catalog.is_allowed("format_disk"))

    def test_a_named_action_is_allowed(self):
        self.assertTrue(catalog.is_allowed(catalog.RESTART_SERVICE))

    def test_the_restart_risk_is_low(self):
        self.assertEqual(catalog.risk_of(catalog.RESTART_SERVICE), catalog.LOW)

    def test_the_package_repair_risk_is_medium(self):
        self.assertEqual(catalog.risk_of(catalog.REPAIR_PACKAGE), catalog.MEDIUM)

    def test_the_snapshot_restore_risk_is_high(self):
        self.assertEqual(catalog.risk_of(catalog.RESTORE_SNAPSHOT), catalog.HIGH)

    def test_a_cache_clear_needs_the_owner_word(self):
        self.assertTrue(catalog.needs_owner_word(catalog.CLEAR_CACHE))

    def test_a_service_restart_does_not_need_the_owner_word_itself(self):
        self.assertFalse(catalog.needs_owner_word(catalog.RESTART_SERVICE))

    def test_a_setting_fix_needs_a_snapshot(self):
        self.assertTrue(catalog.needs_snapshot(catalog.FIX_SETTING))

    def test_a_restart_needs_no_snapshot(self):
        self.assertFalse(catalog.needs_snapshot(catalog.RESTART_SERVICE))


class ValidateTests(unittest.TestCase):
    def test_a_missing_parameter_is_reported(self):
        answer = catalog.validate(catalog.RESTART_SERVICE, {})
        self.assertFalse(answer["ok"])

    def test_a_missing_parameter_is_named(self):
        answer = catalog.validate(catalog.RESTART_SERVICE, {})
        self.assertIn("unit", answer["problems"][0])

    def test_a_complete_request_is_ok(self):
        self.assertTrue(catalog.validate(catalog.RESTART_SERVICE, {"unit": "engine.service"})["ok"])

    def test_a_cache_path_outside_the_roots_is_refused(self):
        answer = catalog.validate(catalog.CLEAR_CACHE, {"path": "/home/ahmed/photos"})
        self.assertFalse(answer["ok"])

    def test_user_data_is_refused_even_when_it_looks_like_a_cache(self):
        answer = catalog.validate(catalog.CLEAR_CACHE, {"path": "/home/ahmed/.cache/thumbs"})
        self.assertFalse(answer["ok"])

    def test_a_cache_path_inside_the_roots_is_allowed(self):
        answer = catalog.validate(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"})
        self.assertTrue(answer["ok"])

    def test_a_setting_outside_etc_is_refused(self):
        answer = catalog.validate(catalog.FIX_SETTING, {"path": "/home/ahmed/notes", "key": "x"})
        self.assertFalse(answer["ok"])

    def test_a_setting_inside_etc_is_allowed(self):
        answer = catalog.validate(catalog.FIX_SETTING, {"path": "/etc/engine/engine.conf", "key": "port"})
        self.assertTrue(answer["ok"])

    def test_a_unit_name_with_a_path_is_refused(self):
        answer = catalog.validate(catalog.RESTART_SERVICE, {"unit": "/etc/systemd/system/x.service"})
        self.assertFalse(answer["ok"])

    def test_a_package_name_with_a_space_is_refused(self):
        answer = catalog.validate(catalog.REPAIR_PACKAGE, {"package": "openssl; rm -rf /"})
        self.assertFalse(answer["ok"])

    def test_the_verdict_carries_the_risk(self):
        self.assertEqual(catalog.validate(catalog.RESTORE_SNAPSHOT, {"snapshot_id": "s1"})["risk"], catalog.HIGH)

    def test_the_verdict_says_whether_the_owner_must_speak(self):
        self.assertTrue(catalog.validate(catalog.CLEAR_CACHE, {"path": "/tmp/x"})["needs_owner_word"])

    def test_an_unknown_action_in_validate_is_refused(self):
        with self.assertRaises(ValueError):
            catalog.validate("format_disk", {})


class DescribeTests(unittest.TestCase):
    def test_the_line_names_the_action(self):
        self.assertIn(catalog.RESTART_SERVICE, catalog.describe(catalog.RESTART_SERVICE))

    def test_the_line_carries_the_risk_label(self):
        self.assertIn(catalog.RISK_LABELS[catalog.HIGH], catalog.describe(catalog.RESTORE_SNAPSHOT))

    def test_the_line_says_when_the_owner_must_speak(self):
        self.assertIn("كلمة المالك", catalog.describe(catalog.FIX_SETTING))

    def test_the_line_says_when_it_cannot_be_undone(self):
        self.assertIn("مش بيرجع", catalog.describe(catalog.RESTORE_SNAPSHOT))

    def test_the_line_says_when_a_snapshot_is_required(self):
        self.assertIn("لقطة", catalog.describe(catalog.REPAIR_PACKAGE))

    def test_the_summary_counts_the_repairs(self):
        self.assertIn("5", catalog.summary())

    def test_the_summary_counts_the_ones_needing_the_owner(self):
        self.assertIn("3", catalog.summary())


class ComponentTests(unittest.TestCase):
    def test_a_service_gets_the_restart(self):
        self.assertEqual([entry["id"] for entry in catalog.for_component("service")], [catalog.RESTART_SERVICE])

    def test_a_package_gets_the_repair(self):
        self.assertEqual([entry["id"] for entry in catalog.for_component("package")], [catalog.REPAIR_PACKAGE])

    def test_a_mount_gets_the_cache_clear(self):
        self.assertEqual([entry["id"] for entry in catalog.for_component("mount")], [catalog.CLEAR_CACHE])

    def test_an_unknown_kind_gets_nothing(self):
        self.assertEqual(catalog.for_component("unknown"), [])


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "repair_catalog.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_every_action_can_be_described(self):
        for entry in catalog.catalog():
            self.assertTrue(catalog.describe(entry["id"]))

    def test_the_irreversible_actions_need_the_owner(self):
        for entry in catalog.catalog():
            if not entry["reversible"]:
                self.assertTrue(entry["needs_owner_word"])

    def test_the_catalog_is_pure(self):
        self.assertEqual(catalog.summary(), catalog.summary())


if __name__ == "__main__":
    unittest.main()
