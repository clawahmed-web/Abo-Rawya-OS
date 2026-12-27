import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from driver_inventory import describe, parse_lspci_devices, summarise_devices

SAMPLE = """00:00.0 Host bridge [0600]: Intel Corporation Device [8086:9b61]
\tSubsystem: ASUSTeK Computer Inc. Device [1043:1d4f]
\tKernel driver in use: skl_uncore
00:02.0 VGA compatible controller [0300]: NVIDIA Corporation GA107M [GeForce RTX 3050 Mobile] [10de:25a2]
\tKernel driver in use: nvidia
\tKernel modules: nouveau, nvidia_drm, nvidia
00:14.0 USB controller [0c03]: Intel Corporation Comet Lake PCH-V USB Controller [8086:a3af]
\tKernel driver in use: xhci_hcd
00:1f.3 Audio device [0403]: Intel Corporation Comet Lake PCH-V cAVS [8086:a3f0]
\tKernel modules: snd_hda_intel
01:00.0 Network controller [0280]: Intel Corporation Wi-Fi 6 AX200 [8086:2723]
\tKernel driver in use: iwlwifi
\tKernel modules: iwlmvm, iwlwifi
"""


class ParseTests(unittest.TestCase):
    def test_parses_slots_classes_ids_drivers_and_modules(self):
        devices = parse_lspci_devices(SAMPLE)
        self.assertEqual(len(devices), 5)
        self.assertEqual(devices[1]["slot"], "00:02.0")
        self.assertEqual(devices[1]["vendor_id"], "10de")
        self.assertEqual(devices[1]["device_id"], "25a2")
        self.assertIn("RTX 3050", devices[1]["class_name"])
        self.assertEqual(devices[1]["driver"], "nvidia")
        self.assertEqual(devices[1]["modules"], ["nouveau", "nvidia_drm", "nvidia"])
        self.assertEqual(devices[3]["driver"], "")
        self.assertEqual(devices[4]["modules"], ["iwlmvm", "iwlwifi"])

    def test_accepts_bytes_and_rejects_empty(self):
        self.assertEqual(len(parse_lspci_devices(SAMPLE.encode("utf-8"))), 5)
        with self.assertRaises(ValueError):
            parse_lspci_devices("")
        with self.assertRaises(ValueError):
            parse_lspci_devices(b"")

    def test_rejects_oversized_and_non_utf8(self):
        with self.assertRaises(ValueError):
            parse_lspci_devices(SAMPLE, max_bytes=16)
        with self.assertRaises(ValueError):
            parse_lspci_devices(b"\xff\xfe broken")
        with self.assertRaises(ValueError):
            parse_lspci_devices(SAMPLE, max_bytes=0)

    def test_ignores_lines_before_the_first_device(self):
        devices = parse_lspci_devices("Kernel modules: stray\n" + SAMPLE)
        self.assertEqual(len(devices), 5)
        self.assertEqual(devices[0]["slot"], "00:00.0")

    def test_rejects_non_text_input(self):
        with self.assertRaises(ValueError):
            parse_lspci_devices(5)


class SummariseTests(unittest.TestCase):
    def test_counts_by_class_and_lists_unbound(self):
        summary = summarise_devices(parse_lspci_devices(SAMPLE))
        self.assertEqual(summary["device_count"], 5)
        self.assertEqual(summary["unbound_count"], 1)
        self.assertEqual(summary["unbound"][0]["slot"], "00:1f.3")
        self.assertEqual(summary["unbound"][0]["modules"], ["snd_hda_intel"])
        self.assertTrue(any("VGA compatible controller" in key for key in summary["by_class"]))

    def test_empty_device_list_is_reported_as_zero(self):
        summary = summarise_devices([])
        self.assertEqual(summary["device_count"], 0)
        self.assertEqual(summary["unbound"], [])

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            summarise_devices("not a list")
        with self.assertRaises(ValueError):
            summarise_devices([{"class_name": "x"}])


class DescribeTests(unittest.TestCase):
    def test_describes_each_state(self):
        self.assertIn("No PCI devices", describe({"device_count": 0, "unbound_count": 0}))
        self.assertIn("every one has a kernel driver", describe({"device_count": 3, "unbound_count": 0}))
        sentence = describe({"device_count": 5, "unbound_count": 1})
        self.assertIn("5 PCI device(s)", sentence)
        self.assertIn("1 have no kernel driver", sentence)

    def test_rejects_bad_summary(self):
        with self.assertRaises(ValueError):
            describe("nope")
        with self.assertRaises(ValueError):
            describe({"device_count": -1, "unbound_count": 0})
        with self.assertRaises(ValueError):
            describe({"device_count": 1})


if __name__ == "__main__":
    unittest.main()
