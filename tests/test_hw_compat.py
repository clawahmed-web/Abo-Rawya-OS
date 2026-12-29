"""A machine that cannot do something should be told so, not found out later."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import hw_compat


def device(**overrides):
    base = {
        "laptop": False,
        "cpu": {"model": "i7-11700", "threads": 16, "virtualization": True},
        "ram": {"total_gb": 16, "sticks": 2},
        "gpu": [{"name": "UHD 750", "vram_gb": 1, "integrated": True},
                {"name": "RTX 3050", "vram_gb": 8, "integrated": False}],
        "free_gb": 60,
        "secure_boot": False,
    }
    base.update(overrides)
    return base


class ReadingTests(unittest.TestCase):
    def test_a_machine_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            hw_compat.classify(["laptop"])

    def test_gpu_must_be_a_list(self):
        with self.assertRaises(ValueError):
            hw_compat.classify(device(gpu={"name": "RTX 3050"}))

    def test_a_card_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            hw_compat.classify(device(gpu=["RTX 3050"]))

    def test_ram_must_be_a_number(self):
        with self.assertRaises(ValueError):
            hw_compat.classify(device(ram={"total_gb": "16", "sticks": 2}))

    def test_negative_ram_is_refused(self):
        with self.assertRaises(ValueError):
            hw_compat.classify(device(ram={"total_gb": -4, "sticks": 2}))


class BootTests(unittest.TestCase):
    def test_enough_ram_boots(self):
        self.assertEqual(hw_compat.classify(device())["boot"]["level"], hw_compat.OK)

    def test_too_little_ram_does_not_boot(self):
        self.assertEqual(hw_compat.classify(device(ram={"total_gb": 2, "sticks": 1}))["boot"]["level"],
                         hw_compat.NO)

    def test_too_little_ram_says_why(self):
        verdict = hw_compat.classify(device(ram={"total_gb": 2, "sticks": 1}))
        self.assertEqual(verdict["boot"]["reason"], hw_compat.NOT_ENOUGH_RAM)

    def test_four_gigabytes_is_a_caveat_not_a_pass(self):
        self.assertEqual(hw_compat.classify(device(ram={"total_gb": 4, "sticks": 1}))["boot"]["level"],
                         hw_compat.CAVEAT)

    def test_a_machine_without_room_does_not_install(self):
        self.assertEqual(hw_compat.classify(device(free_gb=5))["install"]["level"], hw_compat.NO)

    def test_no_room_says_why(self):
        self.assertEqual(hw_compat.classify(device(free_gb=5))["install"]["reason"],
                         hw_compat.NO_DISK)


class VirtualTests(unittest.TestCase):
    def test_virtualisation_makes_a_vm_possible(self):
        self.assertEqual(hw_compat.classify(device())["vm"]["level"], hw_compat.OK)

    def test_without_virtualisation_there_is_no_vm(self):
        verdict = hw_compat.classify(device(cpu={"virtualization": False, "threads": 8}))
        self.assertEqual(verdict["vm"]["reason"], hw_compat.NO_VIRT)

    def test_a_tight_machine_gets_a_caveat(self):
        verdict = hw_compat.classify(device(ram={"total_gb": 6, "sticks": 1}))
        self.assertEqual(verdict["vm"]["level"], hw_compat.CAVEAT)


class GameTests(unittest.TestCase):
    def test_a_real_card_plays(self):
        self.assertEqual(hw_compat.classify(device())["games"]["level"], hw_compat.OK)

    def test_no_card_is_refused(self):
        verdict = hw_compat.classify(device(gpu=[]))
        self.assertEqual(verdict["games"]["reason"], hw_compat.NO_GPU)

    def test_a_small_card_is_a_caveat(self):
        cards = [{"name": "UHD", "vram_gb": 2, "integrated": True}]
        self.assertEqual(hw_compat.classify(device(gpu=cards))["games"]["level"], hw_compat.CAVEAT)


class PassthroughTests(unittest.TestCase):
    def test_a_laptop_is_refused(self):
        self.assertEqual(hw_compat.classify(device(laptop=True))["passthrough"]["level"], hw_compat.NO)

    def test_a_laptop_says_why(self):
        self.assertEqual(hw_compat.classify(device(laptop=True))["passthrough"]["reason"],
                         hw_compat.LAPTOP_PASSTHROUGH)

    def test_a_desktop_with_two_cards_is_allowed(self):
        self.assertEqual(hw_compat.classify(device())["passthrough"]["level"], hw_compat.OK)

    def test_one_card_alone_is_refused(self):
        cards = [{"name": "RTX 3050", "vram_gb": 8, "integrated": False}]
        self.assertEqual(hw_compat.classify(device(gpu=cards))["passthrough"]["reason"],
                         hw_compat.NO_SPARE_GPU)

    def test_a_laptop_is_refused_even_with_two_cards(self):
        self.assertEqual(hw_compat.classify(device(laptop=True))["passthrough"]["level"], hw_compat.NO)


class NoteTests(unittest.TestCase):
    def test_one_stick_is_noted(self):
        verdict = hw_compat.classify(device(ram={"total_gb": 16, "sticks": 1}))
        self.assertIn(hw_compat.SINGLE_CHANNEL, verdict["notes"])

    def test_two_sticks_are_not_noted(self):
        self.assertEqual(hw_compat.classify(device())["notes"], [])

    def test_secure_boot_is_noted(self):
        self.assertIn(hw_compat.SECURE_BOOT, hw_compat.classify(device(secure_boot=True))["notes"])

    def test_a_blocked_boot_makes_the_machine_not_ok(self):
        self.assertFalse(hw_compat.classify(device(ram={"total_gb": 2, "sticks": 1}))["ok"])

    def test_a_laptop_is_still_ok_for_everything_else(self):
        self.assertTrue(hw_compat.classify(device(laptop=True))["ok"])


class LineTests(unittest.TestCase):
    def test_a_clean_machine_has_a_line(self):
        self.assertIn("مفيش مانع", hw_compat.line(hw_compat.classify(device())))

    def test_a_blocked_machine_names_the_area(self):
        self.assertIn("passthrough", hw_compat.line(hw_compat.classify(device(laptop=True))))

    def test_a_line_needs_a_verdict(self):
        with self.assertRaises(ValueError):
            hw_compat.line({"boot": {}})


if __name__ == "__main__":
    unittest.main()
