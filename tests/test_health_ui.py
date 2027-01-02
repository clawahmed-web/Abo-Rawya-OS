"""The health page draws the readings it was given, and never draws a number it was not.

A missing reading is "Unknown" with no bar. Drawing it as a zero would be a number
the machine never said, and a full-width bar under "Unknown" would say the same
thing twice, wrongly.
"""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import health_view  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import health_ui  # noqa: E402

app = QApplication.instance() or QApplication([])

SAMPLE = {"cpu_percent": 12, "memory_percent": 42, "memory_free_gb": 1.6,
          "memory_total_gb": 15.5, "disk_percent": 60, "disk_free_gb": 16.0,
          "disk_total_gb": 40.0, "uptime_seconds": 3600 * 6 + 60 * 7,
          "battery_percent": None, "charging": None}


class Page(unittest.TestCase):
    def build(self, language="en", sample=None, history=None):
        screen = health_view.screen(sample if sample is not None else SAMPLE,
                                    history=history or health_view.History(),
                                    language=language)
        return health_ui.build(screen, language=language)

    def test_a_screen_is_needed(self):
        for bad in (None, [], "health"):
            with self.assertRaises(ValueError):
                health_ui.build(bad)

    def test_the_four_readings_are_drawn_with_their_numbers(self):
        page = self.build()
        self.assertEqual(len(page.rows), 4)
        self.assertEqual([row.value.text() for row in page.rows],
                         ["12% used", "42% used", "60% used", "6 h 7 m"])
        self.assertEqual([row.label.text() for row in page.rows],
                         ["CPU", "Memory", "Disk", "Uptime"])
        self.assertEqual(page.rows[1].detail.text(), "1.6 GB free")

    def test_every_row_keeps_the_name_alone_on_its_own_side(self):
        # The name column must read the same in all four rows: no row hides a
        # number inside its name, and every row puts its reading on the far side.
        page = self.build()
        self.assertEqual([row.label.text() for row in page.rows],
                         ["CPU", "Memory", "Disk", "Uptime"])
        for row in page.rows:
            self.assertNotIn("GB", row.label.text())
            self.assertNotIn("%", row.label.text())

    def test_the_page_speaks_the_language_it_was_given(self):
        page = self.build("ar")
        self.assertEqual(page.title.text(), "صحة النظام")
        self.assertEqual(page.rows[0].label.text(), "المعالج")
        self.assertEqual(page.rows[1].detail.text(), "1.6 GB فاضي")
        self.assertEqual(page.source.text(), "نفس الموديول اللي بيقرأ منه الشريط، وبيتقري كل ثانية.")

    def test_an_unknown_reading_is_a_word_not_a_zero(self):
        page = self.build(sample={})
        for row in page.rows:
            self.assertEqual(row.value.text(), "Unknown")
            self.assertEqual(row.detail.text(), "")

    def test_a_newer_reading_lands_on_the_same_widgets(self):
        page = self.build()
        before = page.rows[0]
        newer = health_view.screen(dict(SAMPLE, cpu_percent=91), language="en")
        page.update_screen(newer)
        self.assertIs(page.rows[0], before)
        self.assertEqual(page.rows[0].value.text(), "91% used")

    def test_the_history_line_counts_the_samples(self):
        history = health_view.History()
        for value in (10, 20):
            history.add({"cpu_percent": value, "memory_percent": 40})
        page = self.build(history=history)
        self.assertEqual(page.history_line.text(),
                         "Sampled while this page was open: 2 samples")

    def test_one_sample_is_drawn_as_a_sentence_not_as_a_line(self):
        spark = health_ui.Sparkline(health_view.chart([12]))
        self.assertFalse(spark.chart["has_line"])
        spark.resize(300, 104)
        spark.grab()  # must not raise: it draws the words, not a dot pretending to be a trend

    def test_a_real_series_is_drawn_with_both_ends_of_its_axis(self):
        spark = health_ui.Sparkline(health_view.chart([3, 1, 2, 8]))
        spark.resize(320, 104)
        spark.grab()
        self.assertEqual(spark.chart["axis_low"], "1%")
        self.assertEqual(spark.chart["axis_high"], "8%")

    def test_a_chart_that_is_not_a_chart_is_refused(self):
        with self.assertRaises(ValueError):
            health_ui.Sparkline([1, 2, 3])
        with self.assertRaises(ValueError):
            health_ui.Sparkline().set_chart("chart")


if __name__ == "__main__":
    unittest.main()
