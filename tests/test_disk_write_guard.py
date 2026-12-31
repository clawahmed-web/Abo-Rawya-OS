"""The last gate before anything writes to a disk."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import disk_write_guard as guard


def request(**kwargs):
    base = {"action": "format", "device": "/dev/sdb", "chosen_device": "/dev/sdb",
            "words": guard.PHRASES["format"], "system_disk": False, "other_system": False}
    base.update(kwargs)
    return base


class AllowedTests(unittest.TestCase):
    def test_a_named_device_with_the_words_is_allowed(self):
        self.assertTrue(guard.check(request())["allowed"])

    def test_a_mount_does_not_need_words(self):
        self.assertTrue(guard.check(request(action="mount_rw", words=None))["allowed"])

    def test_a_resize_does_not_need_words(self):
        self.assertTrue(guard.check(request(action="resize", words=None))["allowed"])

    def test_partitioning_with_its_words_is_allowed(self):
        self.assertTrue(guard.check(request(action="partition",
                                            words=guard.PHRASES["partition"]))["allowed"])

    def test_wiping_with_its_words_is_allowed(self):
        self.assertTrue(guard.check(request(action="wipe",
                                            words=guard.PHRASES["wipe"]))["allowed"])

    def test_the_allowed_line_says_so(self):
        self.assertIn("مسموحة", guard.check(request())["line"])

    def test_the_answer_carries_the_device(self):
        self.assertEqual(guard.check(request())["device"], "/dev/sdb")


class NoChoiceTests(unittest.TestCase):
    def test_no_named_device_is_refused(self):
        self.assertFalse(guard.check(request(chosen_device=None))["allowed"])

    def test_the_refusal_says_why(self):
        self.assertEqual(guard.check(request(chosen_device=None))["reason"], guard.NO_CHOICE)

    def test_a_different_device_is_refused(self):
        self.assertFalse(guard.check(request(chosen_device="/dev/sdc"))["allowed"])

    def test_the_wrong_device_reason_is_given(self):
        self.assertEqual(guard.check(request(chosen_device="/dev/sdc"))["reason"],
                         guard.WRONG_DEVICE)


class DestructiveTests(unittest.TestCase):
    def test_the_system_disk_is_refused(self):
        self.assertFalse(guard.check(request(system_disk=True))["allowed"])

    def test_the_system_disk_reason_is_given(self):
        self.assertEqual(guard.check(request(system_disk=True))["reason"], guard.SYSTEM_DISK)

    def test_the_system_disk_is_refused_even_with_the_words(self):
        self.assertFalse(guard.check(request(system_disk=True,
                                            words=guard.PHRASES["format"]))["allowed"])

    def test_a_disk_with_another_system_is_refused(self):
        self.assertFalse(guard.check(request(other_system=True))["allowed"])

    def test_the_other_system_reason_is_given(self):
        self.assertEqual(guard.check(request(other_system=True))["reason"], guard.OTHER_SYSTEM)

    def test_missing_words_are_refused(self):
        self.assertFalse(guard.check(request(words=None))["allowed"])

    def test_the_words_must_match_exactly(self):
        self.assertFalse(guard.check(request(words="أفهم إن التهيئة بتمسح البيانات."))["allowed"])

    def test_the_wrong_actions_words_are_refused(self):
        self.assertFalse(guard.check(request(action="wipe",
                                            words=guard.PHRASES["format"]))["allowed"])

    def test_the_refusal_names_the_expected_words(self):
        answer = guard.check(request(words=None))
        self.assertIn(guard.PHRASES["format"], answer["reason"])

    def test_an_unknown_disk_state_is_refused(self):
        self.assertFalse(guard.check(request(system_disk=None))["allowed"])

    def test_a_mount_on_an_unknown_disk_is_still_allowed(self):
        self.assertTrue(guard.check(request(action="mount_rw", words=None,
                                            system_disk=None))["allowed"])


class RefusalTests(unittest.TestCase):
    def test_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            guard.check(request(action="shred"))

    def test_a_device_that_is_not_a_device_path_is_refused(self):
        with self.assertRaises(ValueError):
            guard.check(request(device="sdb"))

    def test_a_request_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            guard.check(["format"])

    def test_a_chosen_device_that_is_not_a_path_is_refused(self):
        with self.assertRaises(ValueError):
            guard.check(request(chosen_device="sdb"))


class LineTests(unittest.TestCase):
    def test_the_refused_line_is_the_reason(self):
        self.assertEqual(guard.describe(False, guard.NO_CHOICE), guard.NO_CHOICE)

    def test_the_allowed_line_mentions_the_choice(self):
        self.assertIn("اتسمى", guard.describe(True, ""))

    def test_every_destructive_action_has_words(self):
        for action in guard.DESTRUCTIVE:
            self.assertIn(action, guard.PHRASES)


class SourceTests(unittest.TestCase):
    def test_the_module_writes_to_no_device(self):
        source = (LIB / "disk_write_guard.py").read_text(encoding="utf-8")
        for name in ("subprocess", "mkfs", "parted", "dd ", "open("):
            self.assertNotIn(name, source)

    def test_the_actions_are_the_ones_named(self):
        self.assertEqual(guard.ACTIONS,
                         ("partition", "format", "wipe", "resize", "mount_rw"))


if __name__ == "__main__":
    unittest.main()
