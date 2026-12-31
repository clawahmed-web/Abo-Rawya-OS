"""What mirrors in an Arabic window, and what must never mirror."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import rtl_mirror as mirror


class RulesTests(unittest.TestCase):
    def test_a_table_mirrors_its_columns(self):
        self.assertIn("column_order", mirror.rules("table")["mirror"])

    def test_a_table_keeps_its_numbers(self):
        self.assertIn("numeric_cells", mirror.rules("table")["keep"])

    def test_a_dialog_mirrors_its_buttons(self):
        self.assertIn("button_order", mirror.rules("dialog")["mirror"])

    def test_a_dialog_keeps_its_shortcuts(self):
        self.assertIn("keyboard_shortcuts", mirror.rules("dialog")["keep"])

    def test_a_list_mirrors_its_scrollbar(self):
        self.assertIn("scrollbar_side", mirror.rules("list")["mirror"])

    def test_a_list_keeps_its_paths(self):
        self.assertIn("paths", mirror.rules("list")["keep"])

    def test_a_window_keeps_its_controls_side(self):
        self.assertIn("window_controls_side", mirror.rules("window")["keep"])

    def test_a_window_keeps_its_clocks(self):
        self.assertIn("clocks", mirror.rules("window")["keep"])

    def test_every_kind_has_something_to_mirror(self):
        for kind in mirror.KINDS:
            self.assertTrue(mirror.rules(kind)["mirror"])

    def test_every_kind_keeps_something(self):
        for kind in mirror.KINDS:
            self.assertTrue(mirror.rules(kind)["keep"])

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            mirror.rules("tooltip")

    def test_the_line_counts_the_mirrored_items(self):
        self.assertIn("2", mirror.rules("dialog")["line"])


class IconTests(unittest.TestCase):
    def test_a_chevron_turns(self):
        self.assertTrue(mirror.mirrors_icon("chevron"))

    def test_a_back_arrow_turns(self):
        self.assertTrue(mirror.mirrors_icon("back"))

    def test_a_progress_arrow_turns(self):
        self.assertTrue(mirror.mirrors_icon("progress"))

    def test_a_play_triangle_does_not_turn(self):
        self.assertFalse(mirror.mirrors_icon("play"))

    def test_a_logo_does_not_turn(self):
        self.assertFalse(mirror.mirrors_icon("logo"))

    def test_a_clock_does_not_turn(self):
        self.assertFalse(mirror.mirrors_icon("clock"))

    def test_a_check_does_not_turn(self):
        self.assertFalse(mirror.mirrors_icon("check"))

    def test_the_name_is_read_case_insensitively(self):
        self.assertTrue(mirror.mirrors_icon("Chevron"))

    def test_surrounding_spaces_are_ignored(self):
        self.assertTrue(mirror.mirrors_icon("  arrow  "))

    def test_an_unknown_icon_is_refused(self):
        with self.assertRaises(ValueError):
            mirror.mirrors_icon("unicorn")

    def test_an_empty_icon_is_refused(self):
        with self.assertRaises(ValueError):
            mirror.mirrors_icon("  ")

    def test_an_icon_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            mirror.mirrors_icon(5)


class LayoutTests(unittest.TestCase):
    def test_an_arabic_layout_has_steps(self):
        self.assertTrue(mirror.layout("table")["steps"])

    def test_the_steps_carry_reasons(self):
        self.assertTrue(all(step["reason"] for step in mirror.layout("table")["steps"]))

    def test_the_kept_items_are_marked(self):
        kept = [step for step in mirror.layout("table")["steps"] if step.get("keep")]
        self.assertTrue(kept)

    def test_a_latin_layout_mirrors_nothing(self):
        self.assertEqual(mirror.layout("table", mirrored=False)["steps"], [])

    def test_a_latin_layout_says_so(self):
        self.assertIn("لاتينية", mirror.layout("table", mirrored=False)["line"])

    def test_an_unknown_kind_in_the_layout_is_refused(self):
        with self.assertRaises(ValueError):
            mirror.layout("tooltip")

    def test_a_mirrored_flag_that_is_not_a_bool_is_refused(self):
        with self.assertRaises(ValueError):
            mirror.layout("table", mirrored="yes")


class SourceTests(unittest.TestCase):
    def test_the_module_changes_no_widget(self):
        source = (LIB / "rtl_mirror.py").read_text(encoding="utf-8")
        for name in ("PyQt", "setLayoutDirection", "import os", "open("):
            self.assertNotIn(name, source)

    def test_the_kinds_are_the_ones_named(self):
        self.assertEqual(mirror.KINDS, ("table", "dialog", "list", "window"))


if __name__ == "__main__":
    unittest.main()
