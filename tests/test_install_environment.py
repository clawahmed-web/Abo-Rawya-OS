"""The pre-install environment check must say what it knows and nothing more.

Positive cases cover a laptop on mains and a desktop without a battery; the
negative cases matter most: a battery below the floor blocks the install, a
machine that reports nothing is never called ready, an enabled Secure Boot is
raised before the install instead of after, and an unreadable firmware mode is
reported as unknown rather than assumed.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from install_environment import (LOW_BATTERY_PERCENT, assess_install_environment,
                                 describe_install_environment, read_firmware, read_power)


class Tree:
    """A throwaway /sys-like tree."""

    def __init__(self, root):
        self.root = Path(root)

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def bytes(self, relative, payload):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        return path


class PowerTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.tree = Tree(self._dir.name)

    def test_mains_online_reports_ac(self):
        self.tree.write("AC/type", "Mains\n")
        self.tree.write("AC/online", "1\n")
        self.tree.write("BAT0/type", "Battery\n")
        self.tree.write("BAT0/capacity", "88\n")
        power = read_power(self.tree.root)
        self.assertEqual(power["state"], "ac")
        self.assertEqual(power["battery_percent"], 88)

    def test_mains_offline_with_a_battery_reports_battery(self):
        self.tree.write("AC/type", "Mains\n")
        self.tree.write("AC/online", "0\n")
        self.tree.write("BAT0/type", "Battery\n")
        self.tree.write("BAT0/capacity", "25\n")
        power = read_power(self.tree.root)
        self.assertEqual(power["state"], "battery")
        self.assertEqual(power["battery_percent"], 25)

    def test_a_machine_without_power_nodes_is_unreported_not_ac(self):
        power = read_power(self.tree.root)
        self.assertEqual(power["state"], "unreported")
        self.assertIsNone(power["battery_percent"])
        self.assertIn("no power supply", power["reason"])

    def test_an_absent_battery_is_skipped(self):
        self.tree.write("BAT0/type", "Battery\n")
        self.tree.write("BAT0/present", "0\n")
        self.tree.write("BAT0/capacity", "50\n")
        self.assertEqual(read_power(self.tree.root)["state"], "unreported")

    def test_a_nonsense_capacity_is_ignored(self):
        self.tree.write("BAT0/type", "Battery\n")
        self.tree.write("BAT0/capacity", "not-a-number\n")
        self.assertEqual(read_power(self.tree.root)["state"], "unreported")


class FirmwareTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.tree = Tree(self._dir.name)

    def test_no_efi_directory_is_bios(self):
        firmware = read_firmware(self.tree.root)
        self.assertEqual(firmware["mode"], "bios")
        self.assertIsNone(firmware["secure_boot"])

    def test_secure_boot_enabled_is_read_from_the_variable(self):
        self.tree.write("firmware/efi/efivars/.keep", "")
        self.tree.bytes("firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c",
                        b"\x06\x00\x00\x00\x01")
        firmware = read_firmware(self.tree.root)
        self.assertEqual(firmware["mode"], "uefi")
        self.assertTrue(firmware["secure_boot"])

    def test_secure_boot_disabled_is_read_as_false(self):
        self.tree.write("firmware/efi/efivars/.keep", "")
        self.tree.bytes("firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c",
                        b"\x06\x00\x00\x00\x00")
        self.assertFalse(read_firmware(self.tree.root)["secure_boot"])

    def test_a_missing_variable_leaves_secure_boot_unknown(self):
        self.tree.write("firmware/efi/efivars/.keep", "")
        firmware = read_firmware(self.tree.root)
        self.assertEqual(firmware["mode"], "uefi")
        self.assertIsNone(firmware["secure_boot"])
        self.assertIn("not readable", firmware["reason"])


class VerdictTests(unittest.TestCase):
    def test_mains_with_a_readable_firmware_is_ready(self):
        verdict = assess_install_environment(
            {"state": "ac", "battery_percent": 100, "reason": ""},
            {"mode": "uefi", "secure_boot": False, "reason": ""})
        self.assertEqual(verdict["state"], "ready")
        self.assertEqual(verdict["reasons"], [])
        self.assertIn("passed", describe_install_environment(verdict))

    def test_a_low_battery_blocks_the_install(self):
        verdict = assess_install_environment(
            {"state": "battery", "battery_percent": LOW_BATTERY_PERCENT - 1, "reason": ""},
            {"mode": "uefi", "secure_boot": False, "reason": ""})
        self.assertEqual(verdict["state"], "blocked")
        self.assertIn("below", " ".join(verdict["reasons"]))
        self.assertIn("Do not start", describe_install_environment(verdict))

    def test_a_battery_above_the_floor_is_attention_only(self):
        verdict = assess_install_environment(
            {"state": "battery", "battery_percent": LOW_BATTERY_PERCENT, "reason": ""},
            {"mode": "uefi", "secure_boot": False, "reason": ""})
        self.assertEqual(verdict["state"], "attention")
        self.assertIn("connect mains", " ".join(verdict["reasons"]))

    def test_unreported_power_is_never_ready(self):
        verdict = assess_install_environment(
            {"state": "unreported", "battery_percent": None,
             "reason": "this machine exposes no power supply information"},
            {"mode": "bios", "secure_boot": None, "reason": ""})
        self.assertEqual(verdict["state"], "attention")
        self.assertIn("power supply", " ".join(verdict["reasons"]))

    def test_secure_boot_enabled_is_raised_before_the_install(self):
        verdict = assess_install_environment(
            {"state": "ac", "battery_percent": None, "reason": ""},
            {"mode": "uefi", "secure_boot": True, "reason": ""})
        self.assertEqual(verdict["state"], "attention")
        self.assertIn("Secure Boot", " ".join(verdict["reasons"]))

    def test_an_unknown_firmware_mode_is_attention(self):
        verdict = assess_install_environment(
            {"state": "ac", "battery_percent": None, "reason": ""},
            {"mode": "unknown", "secure_boot": None, "reason": "the firmware directory cannot be read"})
        self.assertEqual(verdict["state"], "attention")
        self.assertIn("firmware", " ".join(verdict["reasons"]))

    def test_unrecognised_facts_are_refused(self):
        with self.assertRaises(ValueError):
            assess_install_environment({"state": "solar"}, {"mode": "uefi"})
        with self.assertRaises(ValueError):
            assess_install_environment({"state": "ac"}, {"mode": "quantum"})
        with self.assertRaises(ValueError):
            assess_install_environment(None, {"mode": "uefi"})

    def test_describe_refuses_an_unknown_verdict(self):
        with self.assertRaises(ValueError):
            describe_install_environment({"state": "maybe"})
        with self.assertRaises(ValueError):
            describe_install_environment(None)


if __name__ == "__main__":
    unittest.main()
