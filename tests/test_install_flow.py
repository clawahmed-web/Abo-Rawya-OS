"""The installer's three steps: each one waits for the owner that answers it."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

import install_flow  # noqa: E402

INVENTORY = [
    {"path": "/dev/nvme0n1", "size_bytes": 500_000_000_000, "protected": False,
     "manual_selection_allowed": True},
    {"path": "/dev/sda", "size_bytes": 250_000_000_000, "protected": True,
     "manual_selection_allowed": False},
]
PROFILE = {"schema_version": 1, "name": "أحمد", "language": "ar",
           "selection": ["everyday"], "created_at": 1767225600}
STORAGE = {"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]}
DRIVERS = {"device_count": 4, "unbound_count": 0, "unbound": []}
PREFLIGHT = {"power": {"source": "ac", "battery_percent": 100},
             "storage": {"free_bytes": 900_000_000_000, "required_bytes": 32_000_000_000},
             "backup": {"verified": True, "age_days": 1},
             "firmware": {"mode": "uefi", "secure_boot": False}}
REQUEST = {"action": "partition", "device": "/dev/nvme0n1", "chosen_device": "/dev/nvme0n1",
           "system_disk": False, "other_system": False,
           "words": "أفهم إن التقسيم بيغيّر القرص"}


def flow(**changes):
    parts = {"inventory": list(INVENTORY), "request": dict(REQUEST),
             "profile_document": dict(PROFILE), "preflight_state": dict(PREFLIGHT),
             "storage_summary": dict(STORAGE), "driver_summary": dict(DRIVERS),
             "language": "ar"}
    for key, value in changes.items():
        parts[key] = value
    return install_flow.build(**parts)


class TheStepsWaitForTheirOwners(unittest.TestCase):
    def test_the_three_steps_are_in_order(self):
        report = flow()
        self.assertEqual([step["id"] for step in report["steps"]], ["disk", "profile", "review"])
        self.assertEqual([step["title"] for step in report["steps"]],
                         ["اختيار القرص", "اختيار الملف الشخصي", "المراجعة قبل الكتابة"])

    def test_with_no_disk_the_flow_stands_on_the_disk(self):
        request = dict(REQUEST)
        request.pop("chosen_device")
        report = flow(request=request)
        self.assertEqual(report["current"], "disk")
        self.assertFalse(report["finished"])
        self.assertEqual(report["missing"], ["disk", "profile", "review"])

    def test_a_disk_the_inventory_never_saw_is_not_a_choice(self):
        request = dict(REQUEST)
        request["chosen_device"] = "/dev/sdz"
        request["device"] = "/dev/sdz"
        report = flow(request=request)
        self.assertEqual(report["current"], "disk")

    def test_a_protected_disk_is_not_a_choice(self):
        request = dict(REQUEST)
        request["chosen_device"] = "/dev/sda"
        request["device"] = "/dev/sda"
        report = flow(request=request)
        self.assertEqual(report["current"], "disk")

    def test_a_later_step_is_never_done_before_an_earlier_one(self):
        request = dict(REQUEST)
        request.pop("chosen_device")
        report = flow(request=request)
        marks = {step["id"]: step["done"] for step in report["steps"]}
        self.assertFalse(marks["disk"])
        self.assertFalse(marks["profile"])
        self.assertFalse(marks["review"])
        self.assertEqual(report["current"], "disk")

    def test_the_profile_reason_is_arabic_and_names_what_is_missing(self):
        report = flow(profile_document={"schema_version": 1})
        self.assertEqual(report["current"], "profile")
        self.assertIn("الملف الشخصي ناقص", report["line"])
        self.assertIn("الاسم", report["line"])
        self.assertNotIn("must be", report["line"])

    def test_a_half_written_profile_is_not_a_profile(self):
        report = flow(profile_document={"schema_version": 99, "name": "x",
                                        "language": "ar", "selection": ["everyday"],
                                        "created_at": 1})
        self.assertEqual(report["current"], "profile")
        self.assertIn("مش مقروء كوثيقة معروفة", report["line"])

    def test_a_disk_and_a_profile_reach_the_review(self):
        report = flow()
        self.assertEqual(report["current"], None)
        self.assertTrue(report["finished"])
        self.assertTrue(report["review"]["may_write"])

    def test_an_unanswered_review_keeps_the_flow_open(self):
        state = dict(PREFLIGHT)
        state["power"] = {"source": "battery", "battery_percent": 12}
        report = flow(preflight_state=state)
        self.assertEqual(report["current"], "review")
        self.assertFalse(report["finished"])
        self.assertFalse(report["review"]["may_write"])
        self.assertIn(report["review"]["line"], report["line"])

    def test_the_review_is_not_built_before_its_two_answers_exist(self):
        request = dict(REQUEST)
        request.pop("chosen_device")
        self.assertIsNone(flow(request=request)["review"])

    def test_an_inventory_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            flow(inventory={"path": "/dev/sda"})


if __name__ == "__main__":
    unittest.main()
