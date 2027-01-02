"""The developer window reads the way the interface reads: Arabic, right to left, uncut."""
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

import developer_studio  # noqa: E402
import localization  # noqa: E402

app = QApplication.instance() or QApplication([])


class TheWindowFollowsTheLanguage(unittest.TestCase):
    def window(self, language="ar"):
        original = developer_studio.load_language
        developer_studio.load_language = lambda: language
        try:
            window = developer_studio.DeveloperStudio(finder=lambda name: "/usr/bin/" + name)
            localization.localize(window, language)
        finally:
            developer_studio.load_language = original
        return window

    def test_the_headers_are_arabic_in_an_arabic_window(self):
        window = self.window("ar")
        headers = [window.table.horizontalHeaderItem(i).text()
                   for i in range(window.table.columnCount())]
        self.assertEqual(headers, ["الأداة", "الغرض", "الحالة", "الحزمة"])
        window.close()

    def test_the_window_is_right_to_left_in_arabic(self):
        window = self.window("ar")
        self.assertEqual(window.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        window.close()

    def test_an_english_window_stays_left_to_right(self):
        window = self.window("en")
        self.assertEqual(window.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        window.close()

    def test_a_latin_name_keeps_its_own_order_inside_the_row(self):
        window = self.window("ar")
        shown = [window.table.item(row, 1).text() for row in range(window.table.rowCount())]
        joined = " ".join(shown)
        # An isolated value carries the isolate marks; what matters is that the value
        # is still "C++" and not reordered to "++C".
        self.assertIn("C++", joined)
        self.assertNotIn("++C", joined)
        window.close()

    def test_the_purpose_is_a_description_and_reads_arabic(self):
        window = self.window("ar")
        purposes = [window.table.item(row, 1).text() for row in range(window.table.rowCount())]
        joined = " ".join(purposes)
        self.assertIn("صدفة أوامر", joined)
        self.assertIn("بيئة تطوير متكاملة", joined)
        # A tool's own name stays a name, and so does the language it is for.
        self.assertIn("C++", joined)
        window.close()

    def test_the_last_row_is_not_half_hidden(self):
        window = self.window("ar")
        table = window.table
        window.show()
        app.processEvents()
        each = table.verticalHeader().defaultSectionSize()
        needed = min(table.rowCount(), 12) * each
        self.assertGreaterEqual(table.viewport().height(), needed)
        window.close()

    def test_no_header_is_cut_off(self):
        window = self.window("ar")
        header = window.table.horizontalHeader()
        metrics = header.fontMetrics()
        for column in range(window.table.columnCount()):
            text = window.table.horizontalHeaderItem(column).text()
            with self.subTest(column=text):
                self.assertGreaterEqual(header.sectionSize(column),
                                        metrics.horizontalAdvance(text))
        window.close()


class TheLaunchedNameIsTheTool(unittest.TestCase):
    """The row shows an isolated name; what the code launches is the raw one."""

    def setUp(self):
        self.app = QApplication.instance() or QApplication(["abo-rawya-tests"])

    def test_a_tool_is_launched_by_its_name_not_by_its_isolated_text(self):
        calls = []
        window = developer_studio.DeveloperStudio(
            finder=lambda name: "/bin/" + name if name == "kate" else None,
            launcher=lambda exe, args: (calls.append((exe, args)) or True, 1))
        self.addCleanup(window.close)
        # The text editor is the tool whose executable is kate, and its shown name
        # carries the isolate marks that must never reach the launcher.
        row = next(index for index in range(window.table.rowCount())
                   if window.table.item(index, 0).data(Qt.ItemDataRole.UserRole) == "Text editor")
        window.table.selectRow(row)
        self.assertTrue(window.open_selected(), "the row that is installed opens")
        self.assertEqual(calls, [("/bin/kate", [])])


if __name__ == "__main__":
    unittest.main()
