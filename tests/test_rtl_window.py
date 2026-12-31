"""The mirroring rules applied to a real table and a real row of buttons."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QPushButton, QTableWidget,
                                 QTableWidgetItem, QWidget)
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import rtl_window  # noqa: E402

app = QApplication.instance() or QApplication([])


def table_with(rows, headers):
    table = QTableWidget()
    table.setColumnCount(len(headers))
    table.setRowCount(len(rows))
    table.setHorizontalHeaderLabels(headers)
    for row, cells in enumerate(rows):
        for column, value in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(value))
    return table


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.table = table_with([["الاسم", "12", "/home/x"], ["ملف", "7", "/etc/y"]],
                                ["البند", "الحجم", "المسار"])
        self.addCleanup(self.table.close)

    def test_the_snapshot_keeps_headers_and_rows_together(self):
        data = rtl_window.snapshot(self.table)
        self.assertEqual(data["headers"], ["البند", "الحجم", "المسار"])
        self.assertEqual(data["rows"][1], ["ملف", "7", "/etc/y"])

    def test_numbers_and_paths_keep_left_to_right_and_arabic_goes_right(self):
        found = rtl_window.alignments(rtl_window.snapshot(self.table))
        self.assertEqual(found[0], rtl_window.RIGHT)
        self.assertEqual(found[1], rtl_window.LEFT)
        self.assertEqual(found[2], rtl_window.LEFT)

    def test_something_that_is_not_a_table_is_refused(self):
        with self.assertRaises(ValueError):
            rtl_window.snapshot(QWidget())


class MirrorTableTests(unittest.TestCase):
    def setUp(self):
        self.table = table_with([["الاسم", "12", "/home/x"], ["ملف", "7", "/etc/y"]],
                                ["البند", "الحجم", "المسار"])
        self.addCleanup(self.table.close)

    def test_the_columns_turn_around_with_their_contents(self):
        result = rtl_window.mirror_table(self.table)
        self.assertEqual(result["columns"], 3)
        self.assertEqual(result["order"], [2, 1, 0])
        self.assertEqual([self.table.horizontalHeaderItem(i).text() for i in range(3)],
                         ["المسار", "الحجم", "البند"])
        self.assertEqual(self.table.item(0, 0).text(), "/home/x")
        self.assertEqual(self.table.item(0, 2).text(), "الاسم")

    def test_a_value_never_ends_up_under_the_wrong_header(self):
        before = rtl_window.snapshot(self.table)
        rtl_window.mirror_table(self.table)
        after = rtl_window.snapshot(self.table)
        pairs_before = sorted(zip(before["headers"], before["rows"][0]))
        pairs_after = sorted(zip(after["headers"], after["rows"][0]))
        self.assertEqual(pairs_before, pairs_after)

    def test_numbers_stay_left_after_the_turn(self):
        rtl_window.mirror_table(self.table)
        numeric = self.table.item(0, 1)
        self.assertEqual(numeric.textAlignment(), rtl_window.LEFT)

    def test_the_arabic_column_goes_right_after_the_turn(self):
        rtl_window.mirror_table(self.table)
        self.assertEqual(self.table.item(0, 2).textAlignment(), rtl_window.RIGHT)

    def test_mirroring_twice_puts_everything_back(self):
        before = rtl_window.snapshot(self.table)
        rtl_window.mirror_table(self.table)
        rtl_window.mirror_table(self.table)
        self.assertEqual(rtl_window.snapshot(self.table), before)

    def test_an_empty_table_is_left_alone(self):
        empty = QTableWidget()
        self.addCleanup(empty.close)
        result = rtl_window.mirror_table(empty)
        self.assertEqual(result["columns"], 0)


class MirrorButtonTests(unittest.TestCase):
    def setUp(self):
        self.container = QWidget()
        self.addCleanup(self.container.close)
        self.layout = QHBoxLayout(self.container)
        self.buttons = [QPushButton(text) for text in ("انسخ الشرح", "افتح المكان", "قفل")]
        for button in self.buttons:
            self.layout.addWidget(button)

    def test_the_buttons_turn_around(self):
        result = rtl_window.mirror_buttons(self.container)
        self.assertEqual(result["buttons"], ["قفل", "افتح المكان", "انسخ الشرح"])

    def test_no_button_is_lost(self):
        rtl_window.mirror_buttons(self.container)
        texts = sorted(button.text() for button in self.container.findChildren(QPushButton))
        self.assertEqual(texts, sorted(["انسخ الشرح", "افتح المكان", "قفل"]))

    def test_a_widget_without_buttons_is_refused(self):
        with self.assertRaises(ValueError):
            rtl_window.mirror_buttons(QWidget())


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.table = table_with([["الاسم", "12"]], ["البند", "الحجم"])
        self.addCleanup(self.table.close)

    def test_arabic_sets_right_to_left_and_turns_the_table(self):
        result = rtl_window.apply(self.table, "table", "ar")
        self.assertEqual(result["direction"], "rtl")
        self.assertEqual(result["moved"]["order"], [1, 0])
        self.assertEqual(self.table.layoutDirection(), Qt.LayoutDirection.RightToLeft)

    def test_english_sets_left_to_right_and_moves_nothing(self):
        result = rtl_window.apply(self.table, "table", "en", mirrored=False)
        self.assertEqual(result["direction"], "ltr")
        self.assertIsNone(result["moved"])
        self.assertEqual(self.table.horizontalHeaderItem(0).text(), "البند")

    def test_a_kind_the_rules_do_not_know_is_refused(self):
        with self.assertRaises(ValueError):
            rtl_window.apply(self.table, "sidebar", "ar")

    def test_a_window_still_gets_its_direction(self):
        window = QWidget()
        self.addCleanup(window.close)
        result = rtl_window.apply(window, "window", "ar")
        self.assertEqual(result["direction"], "rtl")
        self.assertEqual(window.layoutDirection(), Qt.LayoutDirection.RightToLeft)


if __name__ == "__main__":
    unittest.main()
