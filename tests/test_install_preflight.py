"""The four checks before an install, answered as one verdict."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import install_preflight as preflight


def state(**kwargs):
    base = {
        "power": {"source": "mains", "battery_percent": None},
        "storage": {"free_bytes": 40 * 1024 ** 3, "required_bytes": 20 * 1024 ** 3},
        "backup": {"verified": True, "age_days": 3},
        "firmware": {"mode": "uefi", "secure_boot": False},
    }
    base.update(kwargs)
    return base


class ReadyTests(unittest.TestCase):
    def test_a_safe_machine_is_ready(self):
        self.assertEqual(preflight.check(state())["verdict"], preflight.READY)

    def test_a_ready_machine_may_start(self):
        self.assertTrue(preflight.check(state())["can_start"])

    def test_the_ready_line_says_so(self):
        self.assertIn("عدّى", preflight.check(state())["line"])

    def test_exactly_enough_space_is_ready(self):
        answer = preflight.check(state(storage={"free_bytes": 20 * 1024 ** 3,
                                               "required_bytes": 20 * 1024 ** 3}))
        self.assertEqual(answer["verdict"], preflight.READY)


class BlockingTests(unittest.TestCase):
    def test_a_battery_under_forty_blocks(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 20}))
        self.assertEqual(answer["verdict"], preflight.BLOCKED)

    def test_a_blocked_machine_may_not_start(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 20}))
        self.assertFalse(answer["can_start"])

    def test_the_low_battery_reason_is_given(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 20}))
        self.assertIn(preflight.BATTERY_LOW, answer["blocking"])

    def test_forty_percent_is_not_a_block(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 40}))
        self.assertEqual(answer["verdict"], preflight.ATTENTION)

    def test_less_space_than_needed_blocks(self):
        answer = preflight.check(state(storage={"free_bytes": 10 * 1024 ** 3,
                                               "required_bytes": 20 * 1024 ** 3}))
        self.assertEqual(answer["verdict"], preflight.BLOCKED)

    def test_the_space_reason_is_given(self):
        answer = preflight.check(state(storage={"free_bytes": 1, "required_bytes": 20}))
        self.assertIn(preflight.NO_SPACE, answer["blocking"])

    def test_both_hazards_are_listed(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 5},
                                      storage={"free_bytes": 1, "required_bytes": 20}))
        self.assertEqual(len(answer["blocking"]), 2)

    def test_the_blocked_line_carries_the_reason(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 5}))
        self.assertIn("٤٠", answer["line"])


class AttentionTests(unittest.TestCase):
    def test_a_battery_above_forty_needs_a_look(self):
        answer = preflight.check(state(power={"source": "battery", "battery_percent": 80}))
        self.assertEqual(answer["verdict"], preflight.ATTENTION)

    def test_no_verified_backup_needs_a_look(self):
        answer = preflight.check(state(backup={"verified": False, "age_days": None}))
        self.assertIn(preflight.NO_BACKUP, answer["attention"])

    def test_an_old_backup_needs_a_look(self):
        answer = preflight.check(state(backup={"verified": True, "age_days": 90}))
        self.assertIn(preflight.OLD_BACKUP, answer["attention"])

    def test_a_backup_at_the_edge_is_fine(self):
        answer = preflight.check(state(backup={"verified": True, "age_days": 30}))
        self.assertEqual(answer["verdict"], preflight.READY)

    def test_secure_boot_needs_a_look(self):
        answer = preflight.check(state(firmware={"mode": "uefi", "secure_boot": True}))
        self.assertIn(preflight.SECURE_BOOT, answer["attention"])

    def test_bios_mode_needs_a_look(self):
        answer = preflight.check(state(firmware={"mode": "bios", "secure_boot": False}))
        self.assertIn(preflight.NOT_UEFI, answer["attention"])

    def test_unknown_power_needs_a_look(self):
        answer = preflight.check(state(power={"source": "unreported", "battery_percent": None}))
        self.assertIn(preflight.POWER_UNKNOWN, answer["attention"])

    def test_attention_still_allows_the_start(self):
        answer = preflight.check(state(backup={"verified": False, "age_days": None}))
        self.assertTrue(answer["can_start"])

    def test_the_attention_line_lists_the_reasons(self):
        answer = preflight.check(state(backup={"verified": False, "age_days": None}))
        self.assertIn(preflight.NO_BACKUP, answer["line"])


class MissingTests(unittest.TestCase):
    def test_a_missing_half_is_named(self):
        whole = state()
        del whole["backup"]
        answer = preflight.check(whole)
        self.assertEqual(answer["missing"], ["backup"])

    def test_a_missing_half_never_counts_as_a_pass(self):
        answer = preflight.check({"power": {"source": "mains"}})
        self.assertEqual(answer["verdict"], preflight.ATTENTION)

    def test_a_missing_half_is_in_the_line(self):
        answer = preflight.check({"power": {"source": "mains"}})
        self.assertIn("storage", answer["line"])

    def test_everything_missing_is_named(self):
        self.assertEqual(preflight.check({})["missing"], list(preflight.CHECKS))


class FactTests(unittest.TestCase):
    def test_facts_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(["mains"])

    def test_a_battery_percent_above_a_hundred_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(state(power={"source": "battery", "battery_percent": 140}))

    def test_a_negative_free_space_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(state(storage={"free_bytes": -1, "required_bytes": 5}))

    def test_free_space_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(state(storage={"free_bytes": "big", "required_bytes": 5}))

    def test_a_power_half_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(state(power="mains"))

    def test_a_backup_half_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(state(backup=True))

    def test_a_negative_backup_age_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.check(state(backup={"verified": True, "age_days": -1}))

    def test_a_verdict_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            preflight.describe("fine", [], [])


class SourceTests(unittest.TestCase):
    def test_the_module_touches_nothing(self):
        source = (LIB / "install_preflight.py").read_text(encoding="utf-8")
        for name in ("import os", "open(", "subprocess", "socket", "shutil", "mount"):
            self.assertNotIn(name, source)

    def test_the_four_checks_are_the_ones_named(self):
        self.assertEqual(preflight.CHECKS, ("power", "storage", "backup", "firmware"))


if __name__ == "__main__":
    unittest.main()
