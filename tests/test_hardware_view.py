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
        text = view.line(device())
        self.assertEqual(text, "Intel — كرت شاشة · الدرايفر شغال")

    def test_an_unbound_device_says_it_is_a_question(self):
        text = view.line(device(driver="", modules=["nouveau"]))
        self.assertIn("مش مربوط", text)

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
        self.assertEqual(row["reason"], "الدرايفر شغال")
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
        panel = view.panel([device(), device(slot="0000:03:00.0")])
        self.assertEqual(panel["title"], "العتاد والتعريفات")
        self.assertEqual(panel["summary"], "2 من 2 جهاز ليهم درايفر شغال.")
        self.assertIn("جوه الكيرنل", panel["note"])
        self.assertEqual(panel["counts"], {"covered": 2, "kernel_module": 0, "no_driver": 0})
        self.assertEqual(panel["attention"], [])

    def test_a_machine_with_no_devices_says_why_there_is_no_panel(self):
        panel = view.screen("/nonexistent/pci")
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
        panel = view.screen(root)
        self.assertEqual(len(panel["rows"]), 1)
        self.assertIn("Intel", panel["rows"][0]["line"])
        self.assertIn("صوت", panel["rows"][0]["line"])


if __name__ == "__main__":
    unittest.main()
