"""Reading USB devices from the kernel's files, and naming only what is known."""
import os
import tempfile
import unittest

import usb_sysfs as usb


class NamingTests(unittest.TestCase):
    def test_the_device_own_product_string_is_used_first(self):
        item = usb.record("1-1", "0x046d", "0xc52b", "0x00", product="USB Receiver")
        self.assertEqual(usb.label(item), "Logitech — USB Receiver")

    def test_a_product_without_a_known_vendor_still_reads_as_the_device(self):
        item = usb.record("1-1", "0xabcd", "0x1234", "0x00", product="Gadget X")
        self.assertEqual(usb.label(item), "Gadget X")

    def test_a_known_vendor_and_class_name_the_device(self):
        item = usb.record("1-2", "0x046d", "0xc52b", "0x03")
        self.assertEqual(usb.label(item), "Logitech — لوحة مفاتيح أو ماوس")

    def test_an_unknown_vendor_with_a_known_class_says_which_half_is_missing(self):
        item = usb.record("1-2", "0xabcd", "0x1234", "0x08")
        self.assertEqual(usb.label(item),
                         "جهاز abcd:1234 — تخزين، الشركة مش معروفة")

    def test_two_unknowns_are_both_named_as_unknown(self):
        item = usb.record("1-2", "0xabcd", "0x1234", "0x00"[:0] or "0x7f")
        self.assertEqual(usb.label(item),
                         "جهاز abcd:1234 — الشركة والفئة مش معروفين")

    def test_an_unknown_id_never_gets_a_nearby_name(self):
        self.assertEqual(usb.vendor_name("0xabcd"), "")
        self.assertEqual(usb.class_name("0x7f"), "")


class ClassTests(unittest.TestCase):
    def test_the_base_class_decides_the_kind(self):
        self.assertEqual(usb.class_name("0x08"), "تخزين")
        self.assertEqual(usb.class_name("0x090000"), "موزّع USB")
        self.assertEqual(usb.class_name("0xe00101"), "لاسلكي")


class RecordTests(unittest.TestCase):
    def test_a_record_carries_the_shape_the_panel_reads(self):
        item = usb.record("1-1", "0x046d", "0xc52b", "0x03", driver="usbhid")
        for key in ("slot", "class_name", "vendor_id", "device_id", "driver", "modules"):
            self.assertIn(key, item)
        self.assertEqual(item["driver"], "usbhid")
        self.assertEqual(item["vendor_name"], "Logitech")

    def test_ids_that_are_not_four_digits_are_refused(self):
        with self.assertRaises(ValueError):
            usb.record("1-1", "0x46d", "0xc52b", "0x03")

    def test_a_device_without_a_slot_is_refused(self):
        with self.assertRaises(ValueError):
            usb.record("", "0x046d", "0xc52b", "0x03")


class DirectoryTests(unittest.TestCase):
    def test_a_device_directory_is_a_device_and_an_interface_is_not(self):
        self.assertTrue(usb.is_device_dir("1-1"))
        self.assertTrue(usb.is_device_dir("2-3.4"))
        self.assertFalse(usb.is_device_dir("1-1:1.0"))
        self.assertFalse(usb.is_device_dir("usb1"))
        self.assertFalse(usb.is_device_dir(""))


class ReadingTests(unittest.TestCase):
    def tree(self, devices):
        root = tempfile.mkdtemp()
        for name, fields in devices.items():
            base = os.path.join(root, name)
            os.makedirs(base)
            for field, value in fields.items():
                with open(os.path.join(base, field), "w", encoding="utf-8") as handle:
                    handle.write(value + "\n")
        return root

    def test_a_device_becomes_a_record_and_its_interface_is_skipped(self):
        root = self.tree({
            "1-1": {"idVendor": "0x046d", "idProduct": "0xc52b", "bDeviceClass": "0x00",
                    "product": "USB Receiver"},
            "1-1:1.0": {"bInterfaceClass": "0x03"},
        })
        devices = usb.read_devices(root)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]["slot"], "1-1")
        self.assertEqual(devices[0]["product"], "USB Receiver")

    def test_a_device_without_ids_is_skipped_rather_than_half_named(self):
        root = self.tree({"1-2": {"product": "Nameless"}})
        self.assertEqual(usb.read_devices(root), [])

    def test_a_root_that_does_not_exist_answers_nothing(self):
        self.assertEqual(usb.read_devices("/nonexistent/usb"), [])

    def test_the_limit_is_respected(self):
        root = self.tree({"1-{}".format(index): {"idVendor": "0x046d", "idProduct": "0xc52b"}
                          for index in range(1, 5)})
        self.assertEqual(len(usb.read_devices(root, limit=2)), 2)


if __name__ == "__main__":
    unittest.main()
