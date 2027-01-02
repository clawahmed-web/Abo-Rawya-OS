"""The review before a write: every owner asked, and one verdict that needs all three."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

import install_review  # noqa: E402

PROFILE = {"schema_version": 1, "name": "أحمد", "language": "ar",
           "selection": ["everyday"], "created_at": 1767225600}
STORAGE = {"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]}
DRIVERS = {"device_count": 4, "unbound_count": 0, "unbound": []}
GOOD_PREFLIGHT = {"power": {"source": "ac", "battery_percent": 100},
                  "storage": {"free_bytes": 1000, "required_bytes": 100},
                  "backup": {"verified": True, "age_days": 1},
                  "firmware": {"mode": "uefi", "secure_boot": False}}
GOOD_REQUEST = {"action": "partition", "device": "/dev/sda", "chosen_device": "/dev/sda",
                "system_disk": False, "other_system": False,
                "words": "أفهم إن التقسيم بيغيّر القرص"}


def review(**changes):
    parts = {"request": dict(GOOD_REQUEST), "preflight_state": dict(GOOD_PREFLIGHT),
             "profile_document": dict(PROFILE), "storage_summary": dict(STORAGE),
             "driver_summary": dict(DRIVERS)}
    for key, value in changes.items():
        parts[key] = value
    return install_review.build(**parts)


class TheReviewNeedsEveryOwner(unittest.TestCase):
    def test_all_three_agreeing_is_the_only_yes(self):
        report = review()
        self.assertTrue(report["may_write"])
        self.assertEqual(report["refused_by"], [])
        self.assertIn("/dev/sda", report["line"])

    def test_a_blocked_preflight_stops_the_write(self):
        state = dict(GOOD_PREFLIGHT)
        state["power"] = {"source": "battery", "battery_percent": 5}
        report = review(preflight_state=state)
        self.assertFalse(report["may_write"])
        self.assertEqual(report["refused_by"], ["preflight"])
        self.assertIn("التجهيز", report["line"])

    def test_a_blocked_profile_stops_the_write(self):
        # The readiness owner blocks when the storage facts never arrived.
        report = review(storage_summary={"state": "unavailable", "reason": "no lsblk",
                                         "snapshots": []})
        self.assertFalse(report["may_write"])
        self.assertEqual(report["refused_by"], ["readiness"])

    def test_the_guard_refusing_stops_the_write(self):
        request = dict(GOOD_REQUEST)
        request["chosen_device"] = "/dev/sdb"
        report = review(request=request)
        self.assertFalse(report["may_write"])
        self.assertEqual(report["refused_by"], ["guard"])
        self.assertIn("/dev/sda", report["line"])

    def test_every_refusal_is_named_and_none_is_swallowed(self):
        state = dict(GOOD_PREFLIGHT)
        state["power"] = {"source": "battery", "battery_percent": 5}
        request = dict(GOOD_REQUEST)
        request["words"] = ""
        report = review(preflight_state=state, request=request,
                        storage_summary={"state": "unavailable", "reason": "no lsblk",
                                         "snapshots": []})
        self.assertFalse(report["may_write"])
        self.assertEqual(report["refused_by"], ["preflight", "readiness", "guard"])

    def test_the_review_names_the_device_and_the_action_it_was_asked_about(self):
        report = review()
        self.assertEqual(report["device"], "/dev/sda")
        self.assertEqual(report["action"], "partition")

    def test_the_profile_answers_come_from_the_owner_not_recounted_here(self):
        report = review()
        readiness = install_review.install_readiness.build_readiness(
            profile_document=PROFILE, storage_summary=STORAGE, driver_summary=DRIVERS)
        self.assertEqual(report["profile_name"], readiness["profile_name"])
        self.assertEqual(report["package_count"], readiness["package_count"])
        self.assertEqual(report["readiness"]["state"], readiness["state"])

    def test_owner_names_are_joined_with_a_waw_not_a_comma(self):
        state = dict(GOOD_PREFLIGHT)
        state["power"] = {"source": "battery", "battery_percent": 5}
        request = dict(GOOD_REQUEST)
        request["words"] = ""
        report = review(preflight_state=state, request=request)
        self.assertIn("التجهيز وحارس القرص قالوا لأ", report["line"])

    def test_the_readiness_sentence_comes_from_its_owner_in_the_screen_language(self):
        arabic = review(language="ar")
        english = review()
        self.assertIn("حزمة", arabic["readiness"]["line"])
        self.assertIn("package", english["readiness"]["line"])
        self.assertEqual(arabic["readiness"]["state"], english["readiness"]["state"])

    def test_a_request_without_a_device_is_refused_rather_than_guessed(self):
        with self.assertRaises(ValueError):
            review(request={"action": "partition"})

    def test_facts_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            review(preflight_state=["power"])


if __name__ == "__main__":
    unittest.main()
