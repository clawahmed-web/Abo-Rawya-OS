"""The storage dialog is readable: no white blocks, no cut columns, no mirrored brackets."""
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"))

try:  # a review job without Qt skips this module instead of failing it
    from PyQt6.QtCore import Qt  # noqa: E402
    from PyQt6.QtWidgets import QApplication  # noqa: E402
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest("PyQt6 is required for this module: {}".format(exc))

import storage_preflight_ui  # noqa: E402

app = QApplication.instance() or QApplication([])

DISKS = [
    {"path": "/dev/nvme0n1", "size_bytes": 512110190592, "model": "Samsung SSD 980",
     "transport": "nvme", "mountpoints": ["/", "/home"], "protected": True,
     "manual_selection_allowed": False,
     "protection_reasons": ["contains mounted filesystem"],
     "removable": False, "read_only": False},
    {"path": "/dev/sda", "size_bytes": 256060514304, "model": "ST256DM001",
     "transport": "sata", "mountpoints": [], "protected": False,
     "manual_selection_allowed": True, "protection_reasons": [],
     "removable": False, "read_only": False},
    {"path": "/dev/sdb", "size_bytes": 16000000000, "model": "USB Flash",
     "transport": "usb", "mountpoints": [], "protected": False,
     "manual_selection_allowed": True, "protection_reasons": [],
     "removable": True, "read_only": False},
]


class TheStorageDialogIsReadable(unittest.TestCase):
    def dialog(self, language="ar"):
        original = storage_preflight_ui._load_language
        storage_preflight_ui._load_language = lambda: language
        try:
            dialog = storage_preflight_ui.StoragePreflightDialog(reader=lambda: [dict(d) for d in DISKS])
        finally:
            storage_preflight_ui._load_language = original
        dialog.show()
        app.processEvents()
        return dialog

    def test_the_rows_do_not_turn_white(self):
        # The theme has no alternate-row colour, so alternating rows painted as white
        # blocks with light text. The table must not ask for them.
        dialog = self.dialog("ar")
        self.assertFalse(dialog.table.alternatingRowColors())
        dialog.close()

    def test_every_cell_can_be_read_in_full(self):
        dialog = self.dialog("ar")
        table = dialog.table
        self.assertEqual(table.rowCount(), len(DISKS))
        for row in range(table.rowCount()):
            for column in range(table.columnCount()):
                item = table.item(row, column)
                self.assertIsNotNone(item, "cell {} {} is empty".format(row, column))
                self.assertTrue(item.text())
                # Every cell can be read in full: the tooltip carries the text, or for
                # the capacity column the exact byte count behind the rounded value.
                self.assertTrue(item.toolTip())
        dialog.close()

    def test_no_column_is_cut_off(self):
        # The review screen runs offscreen with an 800px screen, so the dialog is
        # clamped there. What matters is that the dialog asks for the width its columns
        # need, and that at that width nothing is cut: a real screen is wider than this.
        dialog = self.dialog("ar")
        table = dialog.table
        needed = sum(table.columnWidth(c) for c in range(table.columnCount()))
        self.assertGreaterEqual(dialog.minimumWidth(), min(needed, 900))
        dialog.resize(max(needed + 40, dialog.minimumWidth()), dialog.height())
        app.processEvents()
        self.assertEqual(table.horizontalScrollBar().maximum(), 0,
                         "the columns do not fit in the table")
        self.assertGreaterEqual(table.viewport().width() + 2, needed)
        dialog.close()

    def test_the_last_row_is_not_half_hidden(self):
        dialog = self.dialog("ar")
        table = dialog.table
        needed = sum(table.rowHeight(r) for r in range(table.rowCount()))
        self.assertGreaterEqual(table.viewport().height(), needed)
        dialog.close()

    def test_an_arabic_header_does_not_mirror_its_brackets(self):
        dialog = self.dialog("ar")
        headers = [dialog.table.horizontalHeaderItem(i).text()
                   for i in range(dialog.table.columnCount())]
        self.assertIn("السعة الخام", headers)
        for header in headers:
            self.assertNotIn("(", header)
        dialog.close()

    def test_a_device_path_keeps_its_leading_slash(self):
        dialog = self.dialog("ar")
        for row, disk in enumerate(DISKS):
            cell = dialog.table.item(row, 0).text()
            self.assertTrue(cell.startswith("\u2066"), "the device path is not isolated")
            self.assertIn(disk["path"], cell)
        dialog.close()

    def test_the_capacity_column_reads_as_a_capacity(self):
        dialog = self.dialog("ar")
        self.assertEqual(dialog.table.horizontalHeaderItem(1).text(), "السعة الخام")
        for row, disk in enumerate(DISKS):
            cell = dialog.table.item(row, 1).text()
            self.assertRegex(cell, r"^\u2066[\d.]+ (TiB|GiB|MiB|KiB)\u2069$")
            # The exact bytes are not lost: they are in the tooltip.
            self.assertIn(str(disk["size_bytes"]), dialog.table.item(row, 1).toolTip())
        dialog.close()

    def test_the_capacity_uses_the_same_unit_as_the_thresholds(self):
        # The two boxes above say GiB. A decimal GB here would be seven per cent larger
        # than the same disk measured in the unit the estimate was computed in.
        dialog = self.dialog("ar")
        for row, disk in enumerate(DISKS):
            cell = dialog.table.item(row, 1).text().strip("\u2066\u2069")
            self.assertTrue(cell.endswith("GiB") or cell.endswith("MiB"), cell)
        dialog.close()

    def test_an_arabic_count_has_its_own_form(self):
        dialog = self.dialog("ar")
        line = dialog.status.text()
        self.assertIn("٣ أقراص", line)  # three disks, not "٣ قرص"
        self.assertNotIn("٣ قرص.", line)
        dialog.close()

    def test_two_columns_never_say_the_same_thing(self):
        dialog = self.dialog("ar")
        for row in range(dialog.table.rowCount()):
            protection = dialog.table.item(row, 4).text()
            capacity = dialog.table.item(row, 5).text()
            self.assertNotEqual(protection, capacity)
        dialog.close()

    def test_the_threshold_sentence_does_not_claim_the_disk_is_full(self):
        dialog = self.dialog("ar")
        for row in range(dialog.table.rowCount()):
            cell = dialog.table.item(row, 5).text()
            self.assertNotIn("بالظبط", cell)
        dialog.close()

    def test_a_mount_path_list_keeps_its_own_order(self):
        dialog = self.dialog("ar")
        cell = dialog.table.item(0, 3).text()
        # The isolate marks are invisible; what matters is that the text still starts
        # with the root path and ends with /home, not the other way round.
        self.assertTrue(cell.startswith("\u2066"), "the path list is not isolated")
        self.assertIn("/, /home", cell)
        dialog.close()

    def test_a_protection_reason_is_arabic(self):
        dialog = self.dialog("ar")
        cell = dialog.table.item(0, 4).text()
        self.assertIn("فيه نظام ملفات متركّب", cell)
        self.assertNotIn("filesystem", cell)
        dialog.close()

    def test_the_dialog_is_right_to_left_in_arabic(self):
        dialog = self.dialog("ar")
        self.assertEqual(dialog.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        dialog.close()


if __name__ == "__main__":
    unittest.main()
