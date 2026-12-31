"""A real window is measured at each scale, and the answer says whether it fits."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication, QLabel, QWidget
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hidpi_fit  # noqa: E402
import window_measure  # noqa: E402

app = QApplication.instance() or QApplication([])

LINE = "الصيانة الذاتية: ٣ أعطال، ٢ أسباب معروفة، ١ مش معروف"


class Label:
    """A widget with the owner's own line in it."""

    def __init__(self, text=LINE, direction=Qt.LayoutDirection.RightToLeft):
        self.widget = QLabel(text)
        self.widget.setLayoutDirection(direction)

    def close(self):
        self.widget.close()


class PixelTests(unittest.TestCase):
    def test_a_font_grows_with_the_scale(self):
        self.assertEqual(window_measure.pixels(13, 100), 13)
        self.assertEqual(window_measure.pixels(13, 150), 20)
        self.assertEqual(window_measure.pixels(13, 200), 26)

    def test_a_scale_outside_the_three_is_refused(self):
        with self.assertRaises(ValueError):
            window_measure.pixels(13, 125)

    def test_a_bool_is_not_a_scale(self):
        with self.assertRaises(ValueError):
            window_measure.pixels(13, True)

    def test_a_font_size_of_zero_is_refused(self):
        with self.assertRaises(ValueError):
            window_measure.pixels(0, 100)


class MeasureTests(unittest.TestCase):
    def setUp(self):
        self.label = Label()
        self.addCleanup(self.label.close)

    def test_the_same_line_needs_more_room_as_the_scale_goes_up(self):
        widths = [window_measure.measure(self.label.widget, scale)[0] for scale in hidpi_fit.SCALES]
        self.assertEqual(widths, sorted(widths))
        self.assertGreater(widths[-1], widths[0])

    def test_measuring_leaves_the_font_as_it_was(self):
        before = self.label.widget.font().pixelSize()
        window_measure.measure(self.label.widget, 200)
        self.assertEqual(self.label.widget.font().pixelSize(), before)

    def test_measuring_something_that_is_not_a_widget_is_refused(self):
        with self.assertRaises(ValueError):
            window_measure.measure("a label", 100)

    def test_a_widget_that_reports_no_size_is_refused(self):
        empty = QWidget()
        self.addCleanup(empty.close)
        empty.sizeHint = lambda: empty.__class__.sizeHint(empty)
        with self.assertRaises(ValueError):
            window_measure.measure(empty, 100)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.label = Label()
        self.addCleanup(self.label.close)

    def test_a_wide_screen_fits_at_every_scale(self):
        for scale in hidpi_fit.SCALES:
            self.assertTrue(window_measure.report(self.label.widget, (1920, 1080), scale)["fits"])

    def test_a_narrow_screen_does_not_fit_at_two_hundred(self):
        answer = window_measure.report(self.label.widget, (360, 240), 200)
        self.assertFalse(answer["fits"])
        self.assertGreater(answer["overflow"][0], 0)

    def test_the_report_says_which_scale_it_is(self):
        self.assertEqual(window_measure.report(self.label.widget, (1920, 1080), 150)["scale"], 150)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.label = Label()
        self.addCleanup(self.label.close)

    def test_the_audit_covers_the_three_scales(self):
        results = window_measure.audit(self.label.widget, (1920, 1080))
        self.assertEqual([row["scale"] for row in results["scales"]], list(hidpi_fit.SCALES))

    def test_the_audit_names_the_largest_scale_that_fits(self):
        wide = window_measure.audit(self.label.widget, (1920, 1080))
        self.assertEqual(wide["best"], 200)

    def test_a_line_says_where_it_stops_fitting(self):
        narrow = window_measure.audit(self.label.widget, (360, 240))
        line = window_measure.line(narrow)
        self.assertIn("٢٠٠", line)
        self.assertIn("زيادة", line)

    def test_a_line_for_a_window_that_fits_everywhere(self):
        wide = window_measure.audit(self.label.widget, (1920, 1080))
        self.assertIn("من غير قص", window_measure.line(wide))

    def test_a_line_needs_an_audit(self):
        with self.assertRaises(ValueError):
            window_measure.line({"best": 100})


if __name__ == "__main__":
    unittest.main()
