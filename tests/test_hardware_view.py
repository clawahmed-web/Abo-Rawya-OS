"""Tests for the hardware panel that arranges names and driver verdicts."""
import unittest

import hardware_view as view


def device(**kw):
    base = {"slot": "0000:00:02.0", "class_name": "كرت شاشة", "vendor_id": "8086",
            "device_id": "9a60", "driver": "i915", "modules": [], "vendor_name": "Intel",
            "class_code": "030000"}
    base.update(kw)
    return base


class LineTests(unittest.TestCase):
    def test_a_line_names_the_device_then_the_driver(self):
        self.assertEqual(view.line(device()), "Intel — كرت شاشة · Driver in use")
        self.assertEqual(view.line(device(), "ar"), "Intel — كرت شاشة · الدرايفر شغال")

    def test_an_unbound_device_says_it_is_a_question(self):
        self.assertIn("not bound", view.line(device(driver="", modules=["nouveau"])))
        self.assertIn("مش مربوط", view.line(device(driver="", modules=["nouveau"]), "ar"))

    def test_an_unknown_device_is_named_as_unknown_not_invented(self):
        item = device(vendor_id="abcd", vendor_name="", class_name="")
        text = view.line(item)
        self.assertIn("الشركة والفئة مش معروفين", text)
        self.assertIn("abcd:9a60", text)


class RowTests(unittest.TestCase):
    def test_rows_come_in_slot_order(self):
        devices = [device(slot="0000:03:00.0"), device(slot="0000:00:02.0")]
        self.assertEqual([row["slot"] for row in view.rows(devices)],
                         ["0000:00:02.0", "0000:03:00.0"])

    def test_a_row_carries_the_verdict_and_its_reason(self):
        row = view.rows([device()])[0]
        self.assertEqual(row["verdict"], "covered")
        self.assertEqual(row["reason"], "Driver in use")
        self.assertEqual(view.rows([device()], "ar")[0]["reason"], "الدرايفر شغال")
        self.assertEqual(row["name"], "Intel — كرت شاشة")

    def test_an_empty_machine_is_refused(self):
        with self.assertRaises(ValueError):
            view.rows([])

    def test_attention_holds_only_the_devices_that_are_not_covered(self):
        devices = [device(), device(slot="0000:03:00.0", driver="", modules=["x"]),
                   device(slot="0000:04:00.0", driver="", modules=[])]
        self.assertEqual([row["slot"] for row in view.attention(devices)],
                         ["0000:03:00.0", "0000:04:00.0"])


class PanelTests(unittest.TestCase):
    def test_the_panel_carries_a_title_a_summary_and_the_note(self):
        panel = view.panel([device(), device(slot="0000:03:00.0")], "ar")
        self.assertEqual(panel["title"], "العتاد والتعريفات")
        self.assertEqual(panel["summary"], "2 من 2 جهاز ليهم درايفر شغال.")
        self.assertIn("جوه الكيرنل", panel["note"])
        self.assertEqual(panel["counts"], {"covered": 2, "kernel_module": 0, "no_driver": 0})
        self.assertEqual(panel["attention"], [])

    def test_a_machine_with_no_devices_says_why_there_is_no_panel(self):
        panel = view.screen("/nonexistent/pci", "/nonexistent/usb", "ar")
        self.assertEqual(panel["rows"], [])
        self.assertIn("مفيش أجهزة مقروءة", panel["summary"])

    def test_the_panel_reads_a_real_tree_of_files(self):
        import os, tempfile
        root = tempfile.mkdtemp()
        base = os.path.join(root, "0000:00:1f.3")
        os.makedirs(base)
        for field, value in (("vendor", "0x8086"), ("device", "0xa0c8"), ("class", "0x040300")):
            with open(os.path.join(base, field), "w", encoding="utf-8") as handle:
                handle.write(value + "\n")
        panel = view.screen(root, "/nonexistent/usb", "ar")
        self.assertEqual(len(panel["rows"]), 1)
        self.assertIn("Intel", panel["rows"][0]["line"])
        self.assertIn("صوت", panel["rows"][0]["line"])


class BothBusesTests(unittest.TestCase):
    def usb_device(self, slot="1-1", **kw):
        base = {"slot": slot, "class_name": "لوحة مفاتيح أو ماوس", "vendor_id": "046d",
                "device_id": "c52b", "driver": "usbhid", "modules": [],
                "vendor_name": "Logitech", "class_code": "03", "bus": "usb"}
        base.update(kw)
        return base

    def test_a_usb_device_is_tagged_as_usb_and_a_pci_one_as_pci(self):
        rows = view.rows([device(), self.usb_device()])
        self.assertEqual([row["bus"] for row in rows], ["pci", "usb"])

    def test_pci_devices_come_before_usb_ones(self):
        rows = view.rows([self.usb_device(), device(slot="0000:00:02.0")])
        self.assertEqual([row["slot"] for row in rows], ["0000:00:02.0", "1-1"])

    def test_a_machine_with_no_devices_names_both_roots(self):
        panel = view.screen("/nonexistent/pci", "/nonexistent/usb", "ar")
        self.assertIn("/nonexistent/pci", panel["summary"])
        self.assertIn("/nonexistent/usb", panel["summary"])

    def test_the_two_buses_are_read_together(self):
        import os, tempfile
        pci = tempfile.mkdtemp(); usb = tempfile.mkdtemp()
        base = os.path.join(pci, "0000:00:02.0"); os.makedirs(base)
        for field, value in (("vendor", "0x8086"), ("device", "0x9a60"), ("class", "0x030000")):
            open(os.path.join(base, field), "w", encoding="utf-8").write(value + "\n")
        ubase = os.path.join(usb, "1-1"); os.makedirs(ubase)
        for field, value in (("idVendor", "0x046d"), ("idProduct", "0xc52b"),
                             ("bDeviceClass", "0x03"), ("product", "USB Receiver")):
            open(os.path.join(ubase, field), "w", encoding="utf-8").write(value + "\n")
        panel = view.screen(pci, usb, "ar")
        self.assertEqual(len(panel["rows"]), 2)
        self.assertIn("USB Receiver", panel["rows"][1]["line"])


if __name__ == "__main__":
    unittest.main()
