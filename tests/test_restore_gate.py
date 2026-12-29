"""A full restore starts only when every condition is already true."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import restore_gate

DIGEST = "ab12cd34" * 8
WORD = "ab12cd34"


def request(**changes):
    item = {
        "target": "system",
        "snapshot": {"digest": DIGEST, "verified": True, "path": "/snap/one"},
        "media": {"kind": "usb", "verified": True},
        "free_gb": 40,
        "confirm": WORD,
    }
    item.update(changes)
    return item


class TargetTests(unittest.TestCase):
    def test_a_missing_target_is_refused(self):
        item = request()
        del item["target"]
        self.assertEqual(restore_gate.gate(item)["reason"], restore_gate.NO_TARGET)

    def test_an_unknown_target_is_refused(self):
        self.assertEqual(restore_gate.gate(request(target="everything"))["reason"], restore_gate.BAD_TARGET)

    def test_files_is_a_target(self):
        self.assertEqual(restore_gate.gate(request(target="files"))["target"], "files")

    def test_the_target_is_lowercased(self):
        self.assertEqual(restore_gate.gate(request(target="SYSTEM"))["target"], "system")

    def test_a_request_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            restore_gate.gate("restore")


class SnapshotTests(unittest.TestCase):
    def test_no_snapshot_is_refused(self):
        self.assertEqual(restore_gate.gate(request(snapshot=None))["reason"], restore_gate.NO_SNAPSHOT)

    def test_a_snapshot_without_a_digest_is_refused(self):
        self.assertEqual(restore_gate.gate(request(snapshot={"verified": True}))["reason"],
                         restore_gate.NO_DIGEST)

    def test_a_short_digest_is_refused(self):
        self.assertEqual(restore_gate.gate(request(snapshot={"digest": "abc", "verified": True}))["reason"],
                         restore_gate.NO_DIGEST)

    def test_an_unverified_snapshot_is_refused(self):
        self.assertEqual(restore_gate.gate(request(snapshot={"digest": DIGEST, "verified": False}))["reason"],
                         restore_gate.UNVERIFIED)

    def test_a_missing_verified_flag_is_refused(self):
        self.assertEqual(restore_gate.gate(request(snapshot={"digest": DIGEST}))["reason"],
                         restore_gate.UNVERIFIED)


class MediaTests(unittest.TestCase):
    def test_a_system_restore_without_media_is_refused(self):
        item = request()
        del item["media"]
        self.assertEqual(restore_gate.gate(item)["reason"], restore_gate.NO_MEDIA)

    def test_unverified_media_is_refused(self):
        self.assertEqual(restore_gate.gate(request(media={"kind": "usb", "verified": False}))["reason"],
                         restore_gate.MEDIA_UNVERIFIED)

    def test_a_file_restore_needs_no_media(self):
        item = request(target="files")
        del item["media"]
        self.assertTrue(restore_gate.gate(item)["ok"])


class SpaceTests(unittest.TestCase):
    def test_no_space_figure_is_refused(self):
        self.assertEqual(restore_gate.gate(request(free_gb=None))["reason"], restore_gate.NO_SPACE)

    def test_too_little_space_is_refused(self):
        self.assertEqual(restore_gate.gate(request(free_gb=4))["reason"], restore_gate.NO_SPACE)

    def test_enough_space_is_accepted(self):
        self.assertTrue(restore_gate.gate(request(free_gb=restore_gate.MIN_FREE_GB))["ok"])

    def test_a_word_for_space_is_refused(self):
        self.assertEqual(restore_gate.gate(request(free_gb="40"))["reason"], restore_gate.NO_SPACE)

    def test_a_boolean_for_space_is_refused(self):
        self.assertEqual(restore_gate.gate(request(free_gb=True))["reason"], restore_gate.NO_SPACE)


class ConfirmationTests(unittest.TestCase):
    def test_no_confirmation_is_refused(self):
        self.assertEqual(restore_gate.gate(request(confirm=None))["reason"], restore_gate.NO_CONFIRM)

    def test_a_blank_confirmation_is_refused(self):
        self.assertEqual(restore_gate.gate(request(confirm="   "))["reason"], restore_gate.NO_CONFIRM)

    def test_the_wrong_word_is_refused(self):
        self.assertEqual(restore_gate.gate(request(confirm="restore"))["reason"], restore_gate.WRONG_CONFIRM)

    def test_the_word_is_the_first_eight_characters(self):
        self.assertEqual(restore_gate.gate(request())["word"], WORD)

    def test_the_word_is_case_insensitive(self):
        self.assertTrue(restore_gate.gate(request(confirm="AB12CD34"))["ok"])

    def test_a_different_digest_needs_a_different_word(self):
        other = "ffffffff" + "ab12cd34" * 7
        self.assertEqual(restore_gate.gate(request(snapshot={"digest": other, "verified": True}))["reason"],
                         restore_gate.WRONG_CONFIRM)

    def test_the_word_needs_a_real_digest(self):
        self.assertIsNone(restore_gate.word("abc"))

    def test_the_word_of_a_missing_digest_is_none(self):
        self.assertIsNone(restore_gate.word(None))


class BusyTests(unittest.TestCase):
    def test_a_restore_already_running_blocks_another(self):
        self.assertEqual(restore_gate.gate(request(in_progress=True))["reason"], restore_gate.BUSY)

    def test_busy_is_checked_before_the_snapshot(self):
        self.assertEqual(restore_gate.gate(request(in_progress=True, snapshot=None))["reason"], restore_gate.BUSY)


class StepTests(unittest.TestCase):
    def test_a_system_restore_checks_the_media_first(self):
        result = restore_gate.gate(request())
        self.assertEqual(result["steps"][0][0], "boot-media")

    def test_a_system_restore_ends_with_a_reboot(self):
        self.assertEqual(restore_gate.gate(request())["steps"][-1][0], "reboot")

    def test_a_file_restore_verifies_before_it_applies(self):
        names = [step[0] for step in restore_gate.gate(request(target="files"))["steps"]]
        self.assertLess(names.index("verify"), names.index("apply"))

    def test_a_file_restore_checks_after_it_applies(self):
        names = [step[0] for step in restore_gate.gate(request(target="files"))["steps"]]
        self.assertLess(names.index("apply"), names.index("check"))

    def test_steps_need_a_snapshot(self):
        with self.assertRaises(ValueError):
            restore_gate.steps("system", "snapshot")


class LineTests(unittest.TestCase):
    def test_a_refusal_is_one_line(self):
        text = restore_gate.line(restore_gate.gate(request(free_gb=1)))
        self.assertIn(restore_gate.NO_SPACE, text)
        self.assertNotIn("\n", text)

    def test_an_allowed_restore_names_the_word(self):
        text = restore_gate.line(restore_gate.gate(request()))
        self.assertIn(WORD, text)
        self.assertNotIn("\n", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            restore_gate.line({"target": "system"})


if __name__ == "__main__":
    unittest.main()
