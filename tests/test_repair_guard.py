"""What a repair may never touch, and what needs the owner's own word."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repair_catalog as catalog
import repair_guard as guard


def request(action="restart_service", params=None, **extra):
    body = {"action": action, "params": params if params is not None else {"unit": "engine.service"}}
    body.update(extra)
    return body


class UnknownActionTests(unittest.TestCase):
    def test_an_unknown_action_is_forbidden(self):
        self.assertEqual(guard.check(request("format_disk"))["verdict"], guard.FORBIDDEN)

    def test_an_unknown_action_says_it_is_not_in_the_catalog(self):
        self.assertIn("مش في الكتالوج", guard.check(request("format_disk"))["reasons"][0])

    def test_an_unknown_action_is_not_allowed(self):
        self.assertFalse(guard.is_allowed(guard.check(request("format_disk"))))

    def test_a_delete_action_is_forbidden(self):
        self.assertEqual(guard.check(request("delete_files"))["verdict"], guard.FORBIDDEN)


class UserDataTests(unittest.TestCase):
    def test_a_cache_clear_inside_home_is_forbidden(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/home/ahmed/.cache/x"},
                                    owner_word="clear_cache"))
        self.assertEqual(answer["verdict"], guard.FORBIDDEN)

    def test_the_user_data_refusal_names_the_path(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/home/ahmed/.cache/x"}))
        self.assertTrue(any("/home/ahmed" in reason for reason in answer["reasons"]))

    def test_a_mount_target_under_media_is_forbidden(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/media/usb/cache"}))
        self.assertEqual(answer["verdict"], guard.FORBIDDEN)

    def test_a_root_path_is_forbidden(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/root/.cache"}))
        self.assertEqual(answer["verdict"], guard.FORBIDDEN)


class SecurityTests(unittest.TestCase):
    def test_turning_off_security_updates_is_forbidden(self):
        answer = guard.check(request(catalog.FIX_SETTING,
                                     {"path": "/etc/apt/apt.conf.d/20auto-upgrades",
                                      "key": "unattended-upgrades"},
                                     owner_word="fix_setting", snapshot_verified=True))
        self.assertEqual(answer["verdict"], guard.FORBIDDEN)

    def test_the_security_refusal_says_why(self):
        answer = guard.check(request(catalog.FIX_SETTING,
                                     {"path": "/etc/apt/apt.conf.d/20auto-upgrades",
                                      "key": "apt-daily"}))
        self.assertIn("تحديثات الأمان", answer["reasons"][0])


class MoneyTests(unittest.TestCase):
    def test_a_money_word_is_forbidden(self):
        answer = guard.check(request(catalog.REPAIR_PACKAGE, {"package": "pay-tool"}))
        self.assertEqual(answer["verdict"], guard.FORBIDDEN)

    def test_the_money_refusal_says_money(self):
        answer = guard.check(request(catalog.REPAIR_PACKAGE, {"package": "invoice-tool"}))
        self.assertIn("فلوس", answer["reasons"][0])


class SnapshotTests(unittest.TestCase):
    def test_a_setting_fix_without_a_snapshot_is_refused(self):
        answer = guard.check(request(catalog.FIX_SETTING, {"path": "/etc/engine/engine.conf", "key": "port"},
                                     owner_word="fix_setting"))
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_the_snapshot_refusal_says_snapshot(self):
        answer = guard.check(request(catalog.FIX_SETTING, {"path": "/etc/engine/engine.conf", "key": "port"},
                                     owner_word="fix_setting"))
        self.assertTrue(any("لقطة" in reason for reason in answer["reasons"]))

    def test_a_verified_snapshot_clears_that_refusal(self):
        answer = guard.check(request(catalog.FIX_SETTING, {"path": "/etc/engine/engine.conf", "key": "port"},
                                     owner_word="fix_setting", snapshot_verified=True))
        self.assertTrue(answer["allowed"])

    def test_a_package_repair_without_a_snapshot_is_refused(self):
        answer = guard.check(request(catalog.REPAIR_PACKAGE, {"package": "openssl"}))
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_a_restart_needs_no_snapshot(self):
        self.assertTrue(guard.check(request())["allowed"])


class OwnerWordTests(unittest.TestCase):
    def test_a_repair_needing_the_word_without_one_is_refused(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}))
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_the_refusal_says_the_word_is_missing(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}))
        self.assertTrue(any("كلمة المالك" in reason for reason in answer["reasons"]))

    def test_the_exact_action_id_is_the_word(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="clear_cache"))
        self.assertTrue(answer["allowed"])

    def test_the_arabic_name_is_the_word_too(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="تفريغ كاش"))
        self.assertTrue(answer["allowed"])

    def test_a_general_go_ahead_is_not_the_word(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="تمام اعمل"))
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_a_word_for_another_action_is_refused(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="restart_service"))
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_the_wrong_word_is_named_in_the_reason(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="تمام"))
        self.assertTrue(any("تمام" in reason for reason in answer["reasons"]))

    def test_a_repair_not_needing_the_word_is_allowed_without_it(self):
        self.assertTrue(guard.check(request())["allowed"])

    def test_the_answer_says_whether_the_word_was_good(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}, owner_word="clear_cache"))
        self.assertTrue(answer["owner_word_ok"])


class ValidationTests(unittest.TestCase):
    def test_a_missing_parameter_is_refused(self):
        answer = guard.check({"action": catalog.RESTART_SERVICE, "params": {}})
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_a_bad_target_is_refused(self):
        answer = guard.check(request(catalog.FIX_SETTING, {"path": "/opt/x.conf", "key": "port"},
                                     owner_word="fix_setting", snapshot_verified=True))
        self.assertEqual(answer["verdict"], guard.REFUSED)

    def test_the_answer_carries_the_risk(self):
        self.assertEqual(guard.check(request())["risk"], catalog.LOW)

    def test_the_answer_carries_reversibility(self):
        self.assertTrue(guard.check(request())["reversible"])

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            guard.check("restart_service")

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            guard.describe("allowed")


class DescribeTests(unittest.TestCase):
    def test_an_allowed_line_says_allowed_and_still_needs_approval(self):
        line = guard.describe(guard.check(request()))
        self.assertIn("مسموح", line)
        self.assertIn("موافقة", line)

    def test_a_refused_line_carries_the_reason(self):
        line = guard.describe(guard.check(request("format_disk")))
        self.assertIn("الكتالوج", line)

    def test_is_allowed_is_false_for_junk(self):
        self.assertFalse(guard.is_allowed(None))
        self.assertFalse(guard.is_allowed({}))


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "repair_guard.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_forbidden_list_wins_over_the_owner_word(self):
        answer = guard.check(request(catalog.CLEAR_CACHE, {"path": "/home/ahmed"}, owner_word="clear_cache"))
        self.assertEqual(answer["verdict"], guard.FORBIDDEN)

    def test_the_guard_is_pure(self):
        first = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}))
        second = guard.check(request(catalog.CLEAR_CACHE, {"path": "/var/cache/apt"}))
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
