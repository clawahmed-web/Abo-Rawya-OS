"""The verdict is read from a tree, so a fake tree can prove every branch."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import hw_check


def machine(ram=16, sticks=2, virtualization=True, gpu=None, laptop=False, free=120, secure=False):
    return {
        "cpu": {"model": "Test CPU", "threads": 8, "virtualization": virtualization},
        "ram": {"total_gb": ram, "sticks": sticks},
        "gpu": gpu if gpu is not None else [
            {"name": "Discrete", "vram_gb": 6, "integrated": False},
            {"name": "Integrated", "vram_gb": 0, "integrated": True},
        ],
        "laptop": laptop,
        "free_gb": free,
        "secure_boot": secure,
    }


class TreeCase(unittest.TestCase):
    """A test that gets a fake filesystem to point the readers at."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.previous = hw_check.ROOT
        hw_check.ROOT = self.root

    def tearDown(self):
        hw_check.ROOT = self.previous

    def write(self, relative, text):
        path = os.path.join(self.root, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)


class CpuTests(TreeCase):
    def test_the_model_and_flags_are_read(self):
        self.write("proc/cpuinfo", "processor\t: 0\nmodel name\t: Intel Test\nflags\t\t: fpu vmx ssse3\n")
        facts = hw_check.cpu_facts()
        self.assertEqual(facts["model"], "Intel Test")
        self.assertTrue(facts["virtualization"])
        self.assertEqual(facts["threads"], 1)

    def test_amd_virtualization_counts(self):
        self.write("proc/cpuinfo", "processor\t: 0\nflags\t\t: svm\n")
        self.assertTrue(hw_check.cpu_facts()["virtualization"])

    def test_no_flag_means_no_virtualization(self):
        self.write("proc/cpuinfo", "processor\t: 0\nflags\t\t: fpu ssse3\n")
        self.assertFalse(hw_check.cpu_facts()["virtualization"])

    def test_two_processors_are_two_threads(self):
        self.write("proc/cpuinfo", "processor\t: 0\nprocessor\t: 1\n")
        self.assertEqual(hw_check.cpu_facts()["threads"], 2)

    def test_a_missing_file_gives_no_model(self):
        self.assertEqual(hw_check.cpu_facts()["model"], "")


class RamTests(TreeCase):
    def test_mem_total_becomes_gigabytes(self):
        self.write("proc/meminfo", "MemTotal:       16384000 kB\nMemFree:  100 kB\n")
        self.assertEqual(hw_check.ram_facts()["total_gb"], 15.6)

    def test_dimms_are_counted(self):
        self.write("sys/devices/system/edac/mc/mc0/dimm_label", "DIMM_A1\n")
        self.write("sys/devices/system/edac/mc/mc1/dimm_label", "DIMM_B1\n")
        self.assertEqual(hw_check.ram_facts()["sticks"], 2)

    def test_an_empty_label_is_not_a_stick(self):
        self.write("sys/devices/system/edac/mc/mc0/dimm_label", "\n")
        self.assertEqual(hw_check.ram_facts()["sticks"], 0)

    def test_no_edac_means_no_stick_count(self):
        self.write("proc/meminfo", "MemTotal:       8000000 kB\n")
        self.assertEqual(hw_check.ram_facts()["sticks"], 0)


class GpuTests(TreeCase):
    def test_a_card_with_memory_is_discrete(self):
        self.write("sys/class/drm/card0/device/product_name", "RTX Test\n")
        self.write("sys/class/drm/card0/device/mem_info_vram_total", str(6 * 1024 ** 3))
        cards = hw_check.gpu_facts()
        self.assertEqual(cards[0]["name"], "RTX Test")
        self.assertEqual(cards[0]["vram_gb"], 6.0)
        self.assertFalse(cards[0]["integrated"])

    def test_a_card_without_memory_is_integrated(self):
        self.write("sys/class/drm/card1/device/product_name", "Iris Test\n")
        cards = hw_check.gpu_facts()
        self.assertEqual(cards[0]["vram_gb"], 0)
        self.assertTrue(cards[0]["integrated"])

    def test_a_card_without_a_name_falls_back_to_the_vendor(self):
        self.write("sys/class/drm/card0/device/vendor", "0x10de\n")
        self.assertIn("0x10de", hw_check.gpu_facts()[0]["name"])

    def test_non_card_entries_are_ignored(self):
        self.write("sys/class/drm/renderD128/product_name", "x\n")
        self.write("sys/class/drm/card0-DP-1/product_name", "y\n")
        self.assertEqual(hw_check.gpu_facts(), [])

    def test_no_drm_directory_gives_no_cards(self):
        self.assertEqual(hw_check.gpu_facts(), [])


class ChassisTests(TreeCase):
    def test_a_laptop_chassis_is_a_laptop(self):
        self.write("sys/class/dmi/id/chassis_type", "10\n")
        self.assertTrue(hw_check.laptop_facts())

    def test_a_desktop_chassis_is_not(self):
        self.write("sys/class/dmi/id/chassis_type", "3\n")
        self.assertFalse(hw_check.laptop_facts())

    def test_a_missing_chassis_is_not_a_laptop(self):
        self.assertFalse(hw_check.laptop_facts())


class SecureBootTests(TreeCase):
    def test_an_efi_variable_ending_in_one_is_on(self):
        self.write("sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c", "\x06\x00\x00\x00\x01")
        self.assertTrue(hw_check.secure_boot())

    def test_an_efi_variable_ending_in_zero_is_off(self):
        self.write("sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c", "\x06\x00\x00\x00\x00")
        self.assertFalse(hw_check.secure_boot())

    def test_a_machine_without_efivars_is_off(self):
        self.assertFalse(hw_check.secure_boot())


class BootTests(unittest.TestCase):
    def test_two_gigabytes_cannot_boot(self):
        self.assertEqual(hw_check.classify(machine(ram=2))["boot"]["level"], hw_check.NO)

    def test_four_gigabytes_is_a_caveat(self):
        self.assertEqual(hw_check.classify(machine(ram=4))["boot"]["level"], hw_check.CAVEAT)

    def test_sixteen_gigabytes_is_fine(self):
        self.assertEqual(hw_check.classify(machine(ram=16))["boot"]["level"], hw_check.OK)

    def test_secure_boot_is_a_note_not_a_block(self):
        verdict = hw_check.classify(machine(secure=True))
        self.assertEqual(verdict["boot"]["level"], hw_check.OK)
        self.assertIn(hw_check.SECURE_BOOT, verdict["notes"])


class InstallTests(unittest.TestCase):
    def test_twenty_gigabytes_is_too_little(self):
        self.assertEqual(hw_check.classify(machine(free=20))["install"]["level"], hw_check.NO)

    def test_twenty_four_gigabytes_is_enough(self):
        self.assertEqual(hw_check.classify(machine(free=24))["install"]["level"], hw_check.OK)

    def test_unknown_space_is_a_note_not_a_refusal(self):
        verdict = hw_check.classify(machine(free=0))
        self.assertEqual(verdict["install"]["level"], hw_check.OK)
        self.assertIn(hw_check.UNKNOWN_SPACE, verdict["notes"])


class VmTests(unittest.TestCase):
    def test_no_virtualization_flag_is_a_no(self):
        self.assertEqual(hw_check.classify(machine(virtualization=False))["vm"]["level"], hw_check.NO)

    def test_low_memory_makes_vm_a_caveat(self):
        self.assertEqual(hw_check.classify(machine(ram=4))["vm"]["level"], hw_check.CAVEAT)

    def test_enough_memory_and_flags_is_ok(self):
        self.assertEqual(hw_check.classify(machine())["vm"]["level"], hw_check.OK)


class GamesTests(unittest.TestCase):
    def test_no_card_is_a_no(self):
        self.assertEqual(hw_check.classify(machine(gpu=[]))["games"]["level"], hw_check.NO)

    def test_an_integrated_card_alone_is_a_no(self):
        cards = [{"name": "Iris", "vram_gb": 0, "integrated": True}]
        self.assertEqual(hw_check.classify(machine(gpu=cards))["games"]["level"], hw_check.NO)

    def test_two_gigabytes_of_vram_is_a_caveat(self):
        cards = [{"name": "Small", "vram_gb": 2, "integrated": False}]
        self.assertEqual(hw_check.classify(machine(gpu=cards))["games"]["level"], hw_check.CAVEAT)

    def test_four_gigabytes_is_fine(self):
        cards = [{"name": "Ok", "vram_gb": 4, "integrated": False}]
        self.assertEqual(hw_check.classify(machine(gpu=cards))["games"]["level"], hw_check.OK)


class PassthroughTests(unittest.TestCase):
    def test_a_laptop_is_always_refused(self):
        self.assertEqual(hw_check.classify(machine(laptop=True))["passthrough"]["level"], hw_check.NO)

    def test_a_desktop_with_one_card_is_refused(self):
        cards = [{"name": "Only", "vram_gb": 8, "integrated": False}]
        self.assertEqual(hw_check.classify(machine(gpu=cards))["passthrough"]["level"], hw_check.NO)

    def test_a_desktop_with_two_cards_is_allowed(self):
        self.assertEqual(hw_check.classify(machine())["passthrough"]["level"], hw_check.OK)


class NotesTests(unittest.TestCase):
    def test_one_stick_is_a_note(self):
        self.assertIn(hw_check.SINGLE_CHANNEL, hw_check.classify(machine(sticks=1))["notes"])

    def test_two_sticks_is_not(self):
        self.assertNotIn(hw_check.SINGLE_CHANNEL, hw_check.classify(machine(sticks=2))["notes"])

    def test_one_stick_on_a_two_gigabyte_machine_is_not_mentioned(self):
        self.assertNotIn(hw_check.SINGLE_CHANNEL, hw_check.classify(machine(ram=2, sticks=1))["notes"])


class VerdictTests(unittest.TestCase):
    def test_a_machine_that_cannot_boot_is_not_ok(self):
        self.assertFalse(hw_check.classify(machine(ram=2))["ok"])

    def test_a_machine_without_disk_is_not_ok(self):
        self.assertFalse(hw_check.classify(machine(free=5))["ok"])

    def test_a_blocked_vm_alone_does_not_stop_the_verdict(self):
        self.assertTrue(hw_check.classify(machine(virtualization=False))["ok"])

    def test_classify_needs_a_mapping(self):
        with self.assertRaises(ValueError):
            hw_check.classify("machine")


class TextTests(unittest.TestCase):
    def test_the_summary_says_yes_when_it_can_boot(self):
        text = hw_check.summary(hw_check.classify(machine()))
        self.assertIn("ينفع", text)

    def test_the_summary_says_no_and_names_the_reason(self):
        text = hw_check.summary(hw_check.classify(machine(ram=2)))
        self.assertIn("ماينفعش", text)
        self.assertIn(hw_check.LABELS["boot"], text)

    def test_the_report_has_one_line_per_purpose(self):
        text = hw_check.report(machine())
        for label in hw_check.LABELS.values():
            self.assertIn(label, text)
        self.assertEqual(len(text.splitlines()), 1 + 5 + 1)

    def test_the_report_marks_a_laptop(self):
        self.assertIn("لابتوب", hw_check.report(machine(laptop=True)))

    def test_the_report_names_the_notes(self):
        self.assertIn(hw_check.SECURE_BOOT, hw_check.report(machine(secure=True)))

    def test_a_summary_needs_a_verdict(self):
        with self.assertRaises(ValueError):
            hw_check.summary({"boot": {"level": hw_check.OK}})


class FactsTests(TreeCase):
    def test_a_fake_tree_produces_a_whole_machine(self):
        self.write("proc/cpuinfo", "processor\t: 0\nmodel name\t: Test\nflags\t\t: vmx\n")
        self.write("proc/meminfo", "MemTotal:       16384000 kB\n")
        self.write("sys/class/dmi/id/chassis_type", "3\n")
        facts = hw_check.machine_facts(space_path=self.root)
        self.assertEqual(facts["cpu"]["model"], "Test")
        self.assertTrue(facts["cpu"]["virtualization"])
        self.assertFalse(facts["laptop"])
        self.assertEqual(facts["gpu"], [])

    def test_an_empty_tree_is_readable_and_honest(self):
        facts = hw_check.machine_facts(space_path=self.root)
        self.assertEqual(facts["cpu"]["model"], "")
        self.assertEqual(facts["ram"]["total_gb"], 0)
        verdict = hw_check.classify(facts)
        self.assertFalse(verdict["ok"])


if __name__ == "__main__":
    unittest.main()
