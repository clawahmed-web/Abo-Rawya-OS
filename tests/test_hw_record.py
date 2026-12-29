"""A record is only worth keeping if it says which BIOS and kernel it ran on."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import hw_record

MACHINE = {
    "bios": "1.23",
    "kernel": "6.12.4",
    "cpu": "i7-1165G7",
    "ram_gb": 16,
    "gpu": ["RTX 3050", "Iris Xe"],
}


def facts(**changes):
    record = dict(MACHINE)
    record.update(changes)
    return record


class FirmwareTests(unittest.TestCase):
    def test_a_missing_bios_is_refused(self):
        self.assertEqual(hw_record.record(facts(bios=None))["reason"], hw_record.NO_BIOS)

    def test_a_blank_bios_is_refused(self):
        self.assertEqual(hw_record.record(facts(bios="  "))["reason"], hw_record.NO_BIOS)

    def test_a_missing_kernel_is_refused(self):
        self.assertEqual(hw_record.record(facts(kernel=None))["reason"], hw_record.NO_KERNEL)

    def test_a_bios_version_with_a_space_is_refused(self):
        self.assertEqual(hw_record.record(facts(bios="1.23 beta"))["reason"], hw_record.BAD_VERSION)

    def test_a_kernel_version_with_a_slash_is_refused(self):
        self.assertEqual(hw_record.record(facts(kernel="6.12/4"))["reason"], hw_record.BAD_VERSION)

    def test_a_plain_version_is_kept(self):
        self.assertEqual(hw_record.record(facts(bios="N2WET22W"))["bios"], "N2WET22W")

    def test_a_version_is_trimmed(self):
        self.assertEqual(hw_record.record(facts(kernel="  6.12.4 "))["kernel"], "6.12.4")


class IdentityTests(unittest.TestCase):
    def test_a_missing_cpu_is_refused(self):
        self.assertEqual(hw_record.record(facts(cpu=None))["reason"], hw_record.NO_CPU)

    def test_a_blank_cpu_is_refused(self):
        self.assertEqual(hw_record.record(facts(cpu="   "))["reason"], hw_record.NO_CPU)

    def test_a_missing_ram_is_refused(self):
        self.assertEqual(hw_record.record(facts(ram_gb=None))["reason"], hw_record.NO_RAM)

    def test_a_zero_ram_is_refused(self):
        self.assertEqual(hw_record.record(facts(ram_gb=0))["reason"], hw_record.BAD_RAM)

    def test_a_word_for_ram_is_refused(self):
        self.assertEqual(hw_record.record(facts(ram_gb="16"))["reason"], hw_record.BAD_RAM)

    def test_a_boolean_for_ram_is_refused(self):
        self.assertEqual(hw_record.record(facts(ram_gb=True))["reason"], hw_record.BAD_RAM)

    def test_a_gpu_list_of_names_is_accepted(self):
        self.assertEqual(hw_record.record(facts())["gpu"], ["Iris Xe", "RTX 3050"])

    def test_a_gpu_string_is_refused(self):
        self.assertEqual(hw_record.record(facts(gpu="RTX 3050"))["reason"], hw_record.BAD_GPU)

    def test_a_blank_gpu_name_is_refused(self):
        self.assertEqual(hw_record.record(facts(gpu=["RTX 3050", " "]))["reason"], hw_record.BAD_GPU)

    def test_no_gpu_list_is_an_empty_list(self):
        self.assertEqual(hw_record.record(facts(gpu=None))["gpu"], [])

    def test_a_record_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            hw_record.record(["bios"])


class DigestTests(unittest.TestCase):
    def test_the_same_facts_give_the_same_digest(self):
        self.assertEqual(hw_record.record(facts())["digest"], hw_record.record(facts())["digest"])

    def test_gpu_order_does_not_change_the_digest(self):
        self.assertEqual(hw_record.record(facts())["digest"],
                         hw_record.record(facts(gpu=["Iris Xe", "RTX 3050"]))["digest"])

    def test_a_bios_change_changes_the_digest(self):
        self.assertNotEqual(hw_record.record(facts())["digest"],
                            hw_record.record(facts(bios="1.24"))["digest"])

    def test_a_ram_change_changes_the_digest(self):
        self.assertNotEqual(hw_record.record(facts())["digest"],
                            hw_record.record(facts(ram_gb=32))["digest"])

    def test_the_digest_is_a_sha256(self):
        digest = hw_record.record(facts())["digest"]
        self.assertEqual(len(digest), 64)
        int(digest, 16)


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.reference = hw_record.record(facts())

    def test_an_identical_machine_is_the_same(self):
        result = hw_record.compare(self.reference, hw_record.record(facts()))
        self.assertEqual(result["verdict"], hw_record.SAME)
        self.assertFalse(result["retest_needed"])

    def test_a_bios_change_is_drift(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(bios="1.24")))
        self.assertEqual(result["verdict"], hw_record.DRIFTED)
        self.assertEqual(result["changes"][0]["field"], "bios")
        self.assertEqual(result["changes"][0]["was"], "1.23")
        self.assertEqual(result["changes"][0]["now"], "1.24")

    def test_a_kernel_change_is_drift(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(kernel="6.13.1")))
        self.assertEqual(result["verdict"], hw_record.DRIFTED)
        self.assertTrue(result["retest_needed"])

    def test_both_changes_are_both_reported(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(bios="1.24", kernel="6.13.1")))
        self.assertEqual([change["field"] for change in result["changes"]], ["bios", "kernel"])

    def test_a_different_cpu_is_a_different_machine(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(cpu="i5-1135G7")))
        self.assertEqual(result["verdict"], hw_record.DIFFERENT)
        self.assertFalse(result["same_machine"])

    def test_a_different_ram_amount_is_a_different_machine(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(ram_gb=32)))
        self.assertEqual(result["verdict"], hw_record.DIFFERENT)

    def test_a_different_gpu_is_a_different_machine(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(gpu=["Iris Xe"])))
        self.assertEqual(result["verdict"], hw_record.DIFFERENT)

    def test_a_different_machine_is_never_marked_for_retest(self):
        result = hw_record.compare(self.reference, hw_record.record(facts(cpu="i5-1135G7")))
        self.assertFalse(result["retest_needed"])

    def test_a_refused_record_cannot_be_compared(self):
        result = hw_record.compare(self.reference, {"ok": False, "reason": hw_record.NO_BIOS})
        self.assertEqual(result["reason"], hw_record.NOT_COMPARABLE)
        self.assertIsNone(result["verdict"])

    def test_comparing_needs_two_records(self):
        with self.assertRaises(ValueError):
            hw_record.compare(self.reference, "machine")


class LineTests(unittest.TestCase):
    def test_a_record_line_names_the_versions(self):
        text = hw_record.line(hw_record.record(facts()))
        self.assertIn("1.23", text)
        self.assertIn("6.12.4", text)
        self.assertNotIn("\n", text)

    def test_a_refusal_line_carries_the_reason(self):
        text = hw_record.line(hw_record.record(facts(kernel=None)))
        self.assertIn(hw_record.NO_KERNEL, text)
        self.assertNotIn("\n", text)

    def test_a_same_line_says_same(self):
        reference = hw_record.record(facts())
        text = hw_record.line(hw_record.compare(reference, hw_record.record(facts())))
        self.assertIn("نفس الجهاز", text)

    def test_a_drift_line_names_the_field(self):
        reference = hw_record.record(facts())
        text = hw_record.line(hw_record.compare(reference, hw_record.record(facts(bios="1.24"))))
        self.assertIn("bios", text)
        self.assertIn("إعادة قياس", text)

    def test_a_different_machine_line_says_so(self):
        reference = hw_record.record(facts())
        text = hw_record.line(hw_record.compare(reference, hw_record.record(facts(cpu="i5-1135G7"))))
        self.assertIn("جهاز مختلف", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            hw_record.line({"digest": "x"})


if __name__ == "__main__":
    unittest.main()
