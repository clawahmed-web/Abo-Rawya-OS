"""Tests for what the hardware panel says about a device's driver."""
import unittest

import hardware_panel as panel


def device(**kw):
    base = {"slot": "00:02.0", "class_name": "VGA compatible controller",
            "vendor_id": "8086", "device_id": "9a60", "driver": "i915", "modules": []}
    base.update(kw)
    return base


class VerdictTests(unittest.TestCase):
    def test_a_bound_driver_is_covered(self):
        self.assertEqual(panel.verdict_for(device()), "covered")

    def test_a_module_without_a_bound_driver_is_a_question(self):
        item = device(driver="", modules=["nouveau", "nvidia"])
        self.assertEqual(panel.verdict_for(item), "kernel_module")

    def test_nothing_bound_and_no_module_is_an_open_question(self):
        self.assertEqual(panel.verdict_for(device(driver="", modules=[])), "no_driver")

    def test_a_device_with_no_slot_is_refused(self):
        with self.assertRaises(ValueError):
            panel.verdict_for(device(slot="  "))

    def test_a_driver_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            panel.verdict_for(device(driver=7))

    def test_an_unknown_verdict_has_no_reason(self):
        with self.assertRaises(ValueError):
            panel.reason_for("installed")


class RowTests(unittest.TestCase):
    def test_a_row_carries_the_class_and_the_reason(self):
        item = panel.row(device())
        self.assertEqual(item["slot"], "00:02.0")
        self.assertEqual(item["class_name"], "VGA compatible controller")
        self.assertEqual(item["verdict"], "covered")
        self.assertIn("الدرايفر شغال", panel.reason_for("covered", "ar"))

    def test_a_row_without_a_class_still_says_something(self):
        item = panel.row(device(class_name=""))
        self.assertIn("00:02.0", item["line"])

    def test_rows_are_in_slot_order(self):
        records = [device(slot="03:00.0"), device(slot="00:02.0")]
        self.assertEqual([item["slot"] for item in panel.rows(records)], ["00:02.0", "03:00.0"])

    def test_an_empty_machine_is_refused(self):
        with self.assertRaises(ValueError):
            panel.rows([])


class Language(unittest.TestCase):
    def test_the_words_follow_the_language_asked_for(self):
        records = [device()]
        self.assertEqual(panel.reason_for("covered"), "Driver in use")
        self.assertEqual(panel.reason_for("covered", "ar"), "الدرايفر شغال")
        self.assertEqual(panel.summary_line(records), "1 of 1 devices have a working driver.")
        self.assertEqual(panel.summary_line(records, "ar"), "1 من 1 جهاز ليهم درايفر شغال.")
        self.assertIn("kernel", panel.kernel_note())
        self.assertIn("الكيرنل", panel.kernel_note("ar"))

    def test_a_language_the_panel_does_not_have_is_refused(self):
        with self.assertRaises(ValueError):
            panel.reason_for("covered", "klingon")


class SummaryTests(unittest.TestCase):
    def test_the_counts_add_up_to_the_devices(self):
        records = [device(), device(slot="03:00.0", driver="", modules=["x"]),
                   device(slot="04:00.0", driver="", modules=[])]
        tally = panel.counts(records)
        self.assertEqual(tally, {"covered": 1, "kernel_module": 1, "no_driver": 1})

    def test_the_summary_line_names_every_number(self):
        records = [device(), device(slot="03:00.0", driver="", modules=["x"]),
                   device(slot="04:00.0", driver="", modules=[])]
        line = panel.summary_line(records, "ar")
        self.assertIn("1 من 3", line)
        self.assertIn("1", line)
        self.assertTrue(line.endswith("."))

    def test_a_fully_covered_machine_says_only_that(self):
        line = panel.summary_line([device(), device(slot="03:00.0")], "ar")
        self.assertEqual(line, "2 من 2 جهاز ليهم درايفر شغال.")

    def test_the_note_never_reads_a_missing_driver_as_a_broken_machine(self):
        note = panel.kernel_note("ar")
        self.assertIn("جوه الكيرنل", note)
        self.assertIn("مش إن الجهاز بايظ", note)


if __name__ == "__main__":
    unittest.main()
