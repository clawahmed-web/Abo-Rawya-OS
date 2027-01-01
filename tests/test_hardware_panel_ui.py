"""The hardware panel as a window: it draws, and it never acts."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import hardware_view as view  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hardware_panel_ui as ui  # noqa: E402

app = QApplication.instance() or QApplication([])


def device(**kw):
    base = {"slot": "0000:00:02.0", "class_name": "كرت شاشة", "vendor_id": "8086",
            "device_id": "9a60", "driver": "i915", "modules": [], "vendor_name": "Intel",
            "class_code": "030000"}
    base.update(kw)
    return base


def panel_of(devices):
    return view.panel(devices, "ar")


class DrawingTests(unittest.TestCase):
    def test_a_panel_that_is_not_a_panel_is_refused(self):
        with self.assertRaises(ValueError):
            ui.build({"title": "x"})

    def test_the_title_and_the_summary_are_the_ones_it_was_given(self):
        widget = ui.build(panel_of([device()]))
        self.assertEqual(widget.title.text(), "العتاد والتعريفات")
        self.assertEqual(widget.summary.text(), "1 من 1 جهاز ليهم درايفر شغال.")

    def test_there_is_one_row_per_device(self):
        widget = ui.build(panel_of([device(), device(slot="0000:03:00.0")]))
        self.assertEqual(len(widget.rows), 2)

    def test_a_row_shows_the_line_the_owner_module_wrote(self):
        panel = panel_of([device()])
        widget = ui.build(panel)
        self.assertEqual(widget.rows[0].label.text(), panel["rows"][0]["line"])

    def test_what_needs_a_look_is_named_above_the_rows(self):
        widget = ui.build(panel_of([device(), device(slot="0000:03:00.0", driver="", modules=[])]), language="ar")
        self.assertEqual(widget.attention_title.text(), "محتاج نظرة")
        self.assertEqual(len(widget.attention_rows()), 1)

    def test_a_clean_machine_says_so_instead_of_showing_an_empty_box(self):
        # Both widgets are held in names: an unreferenced one is collected and its
        # labels go with it.
        arabic = ui.build(panel_of([device()]), language="ar")
        english = ui.build(panel_of([device()]), language="en")
        self.assertEqual(arabic.attention_title.text(), "مفيش حاجة محتاجة نظرة")
        self.assertEqual(english.attention_title.text(), "Nothing needs a look")
        self.assertEqual(arabic.attention_rows(), [])
        self.assertEqual(english.attention_rows(), [])

    def test_each_verdict_has_its_own_colour(self):
        # Keep the panels alive: a row belongs to its panel, and a panel nobody
        # holds is collected along with the widgets inside it.
        covered_panel = ui.build(panel_of([device()]))
        open_panel = ui.build(panel_of([device(driver="", modules=[])]))
        question_panel = ui.build(panel_of([device(driver="", modules=["nouveau"])]))
        self.assertIn(ui.TONE["covered"], covered_panel.rows[0].dot.styleSheet())
        self.assertIn(ui.TONE["no_driver"], open_panel.rows[0].dot.styleSheet())
        self.assertIn(ui.TONE["kernel_module"], question_panel.rows[0].dot.styleSheet())

    def test_the_panel_offers_no_button_at_all(self):
        from PyQt6.QtWidgets import QPushButton
        widget = ui.build(panel_of([device(), device(slot="0000:03:00.0", driver="", modules=[])]))
        self.assertEqual(widget.findChildren(QPushButton), [])

    def test_the_note_about_the_kernel_is_on_the_panel(self):
        widget = ui.build(panel_of([device()]))
        self.assertIn("جوه الكيرنل", widget.note.text())


if __name__ == "__main__":
    unittest.main()
