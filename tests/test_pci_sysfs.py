"""Tests for reading PCI devices from the kernel's files and naming them."""
import os
import tempfile
import unittest

import pci_sysfs as pci


class NamingTests(unittest.TestCase):
    def test_a_known_vendor_and_a_known_class_read_as_a_name(self):
        item = pci.record("00:02.0", "0x8086", "0x9a60", "0x030000")
        self.assertEqual(pci.label(item), "Intel — كرت شاشة")

    def test_a_known_vendor_with_an_unknown_class_says_which_half_is_missing(self):
        item = pci.record("00:02.0", "0x8086", "0x1234", "0x0b0000")
        self.assertEqual(pci.label(item),
                         "جهاز 8086:1234 — الشركة معروفة، الفئة مش معروفة")

    def test_an_unknown_vendor_with_a_known_class_says_so(self):
        item = pci.record("00:02.0", "0xabcd", "0x1234", "0x020000")
        self.assertEqual(pci.label(item),
                         "جهاز abcd:1234 — شبكة سلكية، الشركة مش معروفة")

    def test_two_unknowns_are_both_named_as_unknown(self):
        item = pci.record("00:02.0", "0xabcd", "0x1234", "0x0b0000")
        self.assertEqual(pci.label(item),
                         "جهاز abcd:1234 — الشركة والفئة مش معروفين")

    def test_an_unknown_id_never_gets_a_name_it_does_not_have(self):
        self.assertEqual(pci.vendor_name("0xabcd"), "")
        self.assertEqual(pci.class_name("0x0b0000"), "")

    def test_a_narrow_class_wins_over_its_group(self):
        self.assertEqual(pci.class_name("0x010802"), "قرص NVMe")
        self.assertEqual(pci.class_name("0x020000"), "شبكة سلكية")
        self.assertEqual(pci.class_name("0x028000"), "شبكة لاسلكية")
        self.assertEqual(pci.class_name("0x030000"), "كرت شاشة")

    def test_a_class_with_no_narrow_name_falls_back_to_its_group(self):
        self.assertEqual(pci.class_name("0x020100"), "شبكة")
        self.assertEqual(pci.class_name("0x0c0330"), "متحكم USB")


class RecordTests(unittest.TestCase):
    def test_a_record_carries_the_shape_the_panel_reads(self):
        item = pci.record("00:1f.3", "0x8086", "0xa0c8", "0x040300", driver="snd_hda_intel")
        for key in ("slot", "class_name", "vendor_id", "device_id", "driver", "modules"):
            self.assertIn(key, item)
        self.assertEqual(item["driver"], "snd_hda_intel")
        self.assertEqual(item["modules"], [])
        self.assertEqual(item["vendor_name"], "Intel")

    def test_ids_are_normalised_to_four_lower_hex_digits(self):
        item = pci.record("00:02.0", "0X8086", "0x9A60", "0x030000")
        self.assertEqual(item["vendor_id"], "8086")
        self.assertEqual(item["device_id"], "9a60")

    def test_a_device_without_a_slot_is_refused(self):
        with self.assertRaises(ValueError):
            pci.record("", "0x8086", "0x9a60", "0x030000")

    def test_a_device_without_ids_is_refused(self):
        with self.assertRaises(ValueError):
            pci.record("00:02.0", "", "0x9a60", "0x030000")

    def test_ids_that_are_not_four_digits_are_refused(self):
        with self.assertRaises(ValueError):
            pci.record("00:02.0", "0x808", "0x9a60", "0x030000")


class ReadingTests(unittest.TestCase):
    def make_tree(self, devices):
        root = tempfile.mkdtemp()
        for name, (vendor, device, class_code) in devices.items():
            base = os.path.join(root, name)
            os.makedirs(base)
            for field, value in (("vendor", vendor), ("device", device), ("class", class_code)):
                with open(os.path.join(base, field), "w", encoding="utf-8") as handle:
                    handle.write(value + "\n")
        return root

    def test_a_device_directory_becomes_a_record(self):
        root = self.make_tree({"0000:00:02.0": ("0x8086", "0x9a60", "0x030000")})
        devices = pci.read_devices(root)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]["slot"], "0000:00:02.0")
        self.assertEqual(devices[0]["vendor_name"], "Intel")

    def test_devices_come_back_in_slot_order(self):
        root = self.make_tree({
            "0000:03:00.0": ("0x10de", "0x25a0", "0x030200"),
            "0000:00:02.0": ("0x8086", "0x9a60", "0x030000"),
        })
        self.assertEqual([item["slot"] for item in pci.read_devices(root)],
                         ["0000:00:02.0", "0000:03:00.0"])

    def test_a_device_missing_its_ids_is_skipped_not_half_named(self):
        root = self.make_tree({"0000:00:02.0": ("0x8086", "0x9a60", "0x030000")})
        os.makedirs(os.path.join(root, "0000:00:1f.0"))
        self.assertEqual(len(pci.read_devices(root)), 1)

    def test_a_root_that_does_not_exist_answers_nothing(self):
        self.assertEqual(pci.read_devices("/nonexistent/sys/bus/pci/devices"), [])

    def test_the_limit_is_respected(self):
        root = self.make_tree({
            "0000:00:0{}.0".format(index): ("0x8086", "0x9a60", "0x030000") for index in range(5)
        })
        self.assertEqual(len(pci.read_devices(root, limit=2)), 2)


if __name__ == "__main__":
    unittest.main()
