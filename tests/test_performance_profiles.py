"""A profile for the machine that is actually in front of the owner."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import performance_profiles as profiles


def machine(**kwargs):
    base = {"ram_gb": 16, "ram_sticks": 2, "gpu": "RTX 3050", "disk": "ssd"}
    base.update(kwargs)
    return base


class FactsTests(unittest.TestCase):
    def test_the_facts_come_back(self):
        self.assertEqual(profiles.facts(machine())["ram_gb"], 16)

    def test_a_negative_memory_is_refused(self):
        with self.assertRaises(ValueError):
            profiles.facts(machine(ram_gb=-8))

    def test_a_memory_of_text_is_refused(self):
        with self.assertRaises(ValueError):
            profiles.facts(machine(ram_gb="16"))

    def test_zero_sticks_is_refused(self):
        with self.assertRaises(ValueError):
            profiles.facts(machine(ram_sticks=0))

    def test_an_empty_gpu_is_refused(self):
        with self.assertRaises(ValueError):
            profiles.facts(machine(gpu="  "))

    def test_a_disk_that_is_neither_is_refused(self):
        with self.assertRaises(ValueError):
            profiles.facts(machine(disk="nvme"))

    def test_facts_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            profiles.facts(["16"])


class PickTests(unittest.TestCase):
    def test_eight_gigabytes_is_economy(self):
        self.assertEqual(profiles.choose(machine(ram_gb=8))["profile"], profiles.ECONOMY)

    def test_a_machine_with_no_graphics_is_economy(self):
        self.assertEqual(profiles.choose(machine(gpu="none"))["profile"], profiles.ECONOMY)

    def test_an_hdd_is_economy(self):
        self.assertEqual(profiles.choose(machine(disk="hdd"))["profile"], profiles.ECONOMY)

    def test_sixteen_on_two_sticks_with_a_card_is_performance(self):
        self.assertEqual(profiles.choose(machine())["profile"], profiles.PERFORMANCE)

    def test_sixteen_on_one_stick_is_balanced(self):
        self.assertEqual(profiles.choose(machine(ram_sticks=1))["profile"], profiles.BALANCED)

    def test_thirty_two_on_two_sticks_is_performance(self):
        self.assertEqual(profiles.choose(machine(ram_gb=32))["profile"], profiles.PERFORMANCE)

    def test_twelve_gigabytes_is_balanced(self):
        self.assertEqual(profiles.choose(machine(ram_gb=12))["profile"], profiles.BALANCED)

    def test_the_economy_profile_has_fewer_vm_gigabytes(self):
        economy = profiles.choose(machine(ram_gb=8))["settings"]
        full = profiles.choose(machine())["settings"]
        self.assertLess(economy["vm_memory_gb"], full["vm_memory_gb"])

    def test_the_economy_profile_has_no_animations(self):
        self.assertFalse(profiles.choose(machine(ram_gb=8))["settings"]["animations"])

    def test_the_full_profile_has_full_effects(self):
        self.assertEqual(profiles.choose(machine())["settings"]["effects"], "full")


class ReasonTests(unittest.TestCase):
    def test_the_small_machine_reason_is_given(self):
        answer = profiles.choose(machine(ram_gb=8))
        self.assertTrue(any("٨" in reason for reason in answer["reasons"]))

    def test_one_stick_is_named_as_a_reason(self):
        answer = profiles.choose(machine(ram_sticks=1))
        self.assertTrue(any("شريحة واحدة" in reason for reason in answer["reasons"]))

    def test_no_graphics_is_named_as_a_reason(self):
        answer = profiles.choose(machine(gpu="none"))
        self.assertTrue(any("كرت شاشة" in reason for reason in answer["reasons"]))

    def test_an_hdd_is_named_as_a_reason(self):
        answer = profiles.choose(machine(disk="hdd"))
        self.assertTrue(any("ميكانيكي" in reason for reason in answer["reasons"]))

    def test_one_stick_is_in_the_line(self):
        self.assertIn("شريحة واحدة", profiles.choose(machine(ram_sticks=1))["line"])


class UnknownTests(unittest.TestCase):
    def test_a_machine_with_no_memory_is_unknown(self):
        self.assertEqual(profiles.choose({"ram_sticks": 2, "gpu": "x", "disk": "ssd"})["state"],
                         profiles.UNKNOWN)

    def test_the_missing_fact_is_named(self):
        answer = profiles.choose({"ram_sticks": 2, "gpu": "x", "disk": "ssd"})
        self.assertEqual(answer["missing"], ["ram_gb"])

    def test_nothing_is_applied_when_it_is_unknown(self):
        answer = profiles.choose({"ram_sticks": 2, "gpu": "x", "disk": "ssd"})
        self.assertEqual(answer["settings"], {})
        self.assertIsNone(answer["profile"])

    def test_the_line_names_what_is_missing(self):
        answer = profiles.choose({"ram_sticks": 2, "gpu": "x", "disk": "ssd"})
        self.assertIn("ram_gb", answer["line"])

    def test_every_missing_fact_is_named(self):
        answer = profiles.choose({})
        self.assertEqual(answer["missing"], ["ram_gb", "ram_sticks", "gpu", "disk"])


class LineTests(unittest.TestCase):
    def test_the_line_for_economy(self):
        self.assertIn("اقتصادي", profiles.choose(machine(ram_gb=8))["line"])

    def test_the_line_for_balanced(self):
        self.assertIn("متوازن", profiles.choose(machine(ram_gb=12))["line"])

    def test_the_line_for_performance(self):
        self.assertIn("الكامل", profiles.choose(machine())["line"])

    def test_a_profile_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            profiles.describe("turbo", {})


class SourceTests(unittest.TestCase):
    def test_the_module_writes_nothing(self):
        source = (LIB / "performance_profiles.py").read_text(encoding="utf-8")
        for name in ("import os", "open(", "subprocess", "socket", "shutil"):
            self.assertNotIn(name, source)

    def test_the_three_profiles_are_the_ones_offered(self):
        self.assertEqual(profiles.PROFILES, (profiles.ECONOMY, profiles.BALANCED, profiles.PERFORMANCE))


if __name__ == "__main__":
    unittest.main()
