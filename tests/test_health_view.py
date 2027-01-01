"""The health page says what the bar says, from the same module, and keeps its own samples.

The point of these tests is the one rule that makes this page worth having: it does
not open a second source. Every reading it shows comes from `system_status`, the
module the island reads, so a CPU percentage on the page that disagreed with the
bar would be a bug in this file, not a matter of taste.
"""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import health_view  # noqa: E402
import system_status  # noqa: E402


def status(**overrides):
    values = dict(memory_percent=42, uptime_seconds=3600 * 6 + 60 * 7,
                  battery_percent=None, charging=None,
                  memory_free_gb=1.6, memory_total_gb=15.5,
                  disk_free_gb=16.0, disk_total_gb=40.0)
    values.update(overrides)
    return system_status.Status(**values)


class Words(unittest.TestCase):
    def test_a_language_is_one_of_the_two_it_has(self):
        self.assertEqual(health_view.words("ar")["title"], "صحة النظام")
        self.assertEqual(health_view.words("en")["title"], "System health")
        with self.assertRaises(ValueError):
            health_view.words("fr")

    def test_the_page_reads_the_same_module_the_bar_reads(self):
        # Not the behaviour of a copy: the default reader is system_status itself.
        self.assertIs(health_view.Sampler()._status_reader, system_status.read_status)

    def test_every_word_a_reading_needs_exists_in_both_languages(self):
        for language in health_view.LABELS:
            said = health_view.words(language)
            for key in health_view.ORDER + ("unknown", "measuring", "free", "history"):
                self.assertTrue(said[key].strip(), (language, key))


class HistoryTests(unittest.TestCase):
    def test_a_limit_is_a_whole_number_above_zero(self):
        for bad in (0, -3, 2.5, "60", None):
            with self.assertRaises(ValueError):
                health_view.History(bad)

    def test_a_sample_is_a_mapping(self):
        history = health_view.History()
        with self.assertRaises(ValueError):
            history.add(["cpu_percent", 3])

    def test_old_samples_go_and_the_newest_stay(self):
        history = health_view.History(limit=3)
        for index in range(5):
            history.add({"cpu_percent": index}, now=100 + index)
        self.assertEqual(len(history), 3)
        self.assertEqual(history.series("cpu_percent"), [2, 3, 4])
        self.assertEqual(history.samples[0]["at"], 102.0)

    def test_a_reading_that_is_not_a_number_is_not_a_point(self):
        history = health_view.History()
        history.add({"cpu_percent": None})
        history.add({"cpu_percent": 7})
        history.add({"memory_percent": 40})
        self.assertEqual(history.series("cpu_percent"), [7])
        self.assertEqual(history.series("memory_percent"), [40])

    def test_no_samples_is_none_not_zero(self):
        self.assertIsNone(health_view.History().stats("cpu_percent"))

    def test_stats_say_the_low_the_high_and_the_last(self):
        history = health_view.History()
        for value in (12, 4, 30):
            history.add({"cpu_percent": value})
        stats = history.stats("cpu_percent")
        self.assertEqual((stats["low"], stats["high"], stats["last"], stats["count"]),
                         (4, 30, 30, 3))
        self.assertAlmostEqual(stats["mean"], 46 / 3)


class Rows(unittest.TestCase):
    def test_the_first_moment_measures_the_cpu_instead_of_calling_it_unknown(self):
        sample = {"cpu_percent": None}
        self.assertEqual(health_view.rows(sample, "en", measuring=True)[0]["value"],
                         "Measuring...")
        self.assertEqual(health_view.rows(sample, "en", measuring=False)[0]["value"],
                         "Unknown")
        self.assertEqual(health_view.rows(sample, "ar", measuring=True)[0]["value"],
                         "بيتقيس...")

    def test_a_share_is_a_percentage_and_never_leaves_zero_to_hundred(self):
        rows = health_view.rows({"cpu_percent": 140, "memory_percent": -8})
        self.assertEqual(rows[0]["value"], "100% used")
        self.assertEqual(rows[0]["share"], 100)
        self.assertEqual(rows[1]["value"], "0% used")
        self.assertEqual(rows[1]["share"], 0)

    def test_the_free_space_is_shown_next_to_the_share(self):
        rows = health_view.rows({"memory_percent": 42, "memory_free_gb": 1.63,
                                 "disk_percent": 60, "disk_free_gb": 16.04}, "en")
        self.assertEqual(rows[1]["detail"], "1.6 GB free")
        self.assertEqual(rows[2]["detail"], "16.0 GB free")
        rows = health_view.rows({"memory_percent": 42, "memory_free_gb": 1.6}, "ar")
        self.assertEqual(rows[1]["detail"], "1.6 GB فاضي")

    def test_uptime_is_hours_and_minutes_in_the_language_of_the_page(self):
        rows = health_view.rows({"uptime_seconds": 3600 * 6 + 60 * 7}, "en")
        self.assertEqual(rows[3]["value"], "6 h 7 m")
        rows = health_view.rows({"uptime_seconds": 3600 * 6 + 60 * 7}, "ar")
        self.assertEqual(rows[3]["value"], "6 س 7 د")

    def test_every_percentage_says_what_it_is(self):
        # "97%" beside "16.0 GB free" can be read either way; the word settles it.
        rows = health_view.rows({"cpu_percent": 12, "memory_percent": 42,
                                 "disk_percent": 97}, "en")
        self.assertEqual([row["value"] for row in rows[:3]],
                         ["12% used", "42% used", "97% used"])
        rows = health_view.rows({"cpu_percent": 12, "memory_percent": 42,
                                 "disk_percent": 97}, "ar")
        self.assertEqual([row["value"] for row in rows[:3]],
                         ["12% مستخدم", "42% مستخدم", "97% مستخدم"])

    def test_an_unreadable_machine_is_unknown_and_has_no_bar(self):
        rows = health_view.rows({}, "en")
        self.assertEqual([row["id"] for row in rows], ["cpu", "memory", "disk", "uptime"])
        for row in rows:
            self.assertEqual(row["value"], "Unknown")
            self.assertIsNone(row["share"])


class SamplerTests(unittest.TestCase):
    def test_the_cpu_needs_two_moments_and_the_page_waits_for_them(self):
        times = iter([(100, 1000), (200, 2000)])
        sampler = health_view.Sampler(status_reader=status, cpu_reader=lambda: next(times))
        self.assertIsNone(sampler.read()["cpu_percent"])
        self.assertEqual(sampler.read()["cpu_percent"], 10)

    def test_an_unreadable_cpu_stays_unknown_instead_of_becoming_zero(self):
        sampler = health_view.Sampler(status_reader=status, cpu_reader=lambda: None)
        self.assertIsNone(sampler.read()["cpu_percent"])
        self.assertIsNone(sampler.read()["cpu_percent"])

    def test_disk_and_memory_are_the_same_numbers_the_bar_gets(self):
        sampler = health_view.Sampler(status_reader=status, cpu_reader=lambda: None)
        reading = sampler.read()
        self.assertEqual(reading["memory_percent"], 42)
        self.assertEqual(reading["disk_percent"], 60)
        self.assertEqual(reading["disk_free_gb"], 16.0)
        self.assertEqual(reading["uptime_seconds"], 6 * 3600 + 7 * 60)

    def test_a_disk_that_cannot_be_read_is_unknown(self):
        sampler = health_view.Sampler(
            status_reader=lambda: status(disk_free_gb=None, disk_total_gb=None),
            cpu_reader=lambda: None)
        self.assertIsNone(sampler.read()["disk_percent"])


class ChartTests(unittest.TestCase):
    def test_one_sample_is_not_a_line(self):
        chart = health_view.chart([12])
        self.assertFalse(chart["has_line"])
        self.assertEqual(chart["points"], [])
        self.assertTrue(chart["empty"].strip())
        self.assertFalse(health_view.chart([])["has_line"])

    def test_the_axis_is_the_range_the_samples_covered_not_zero_to_hundred(self):
        # A 0-100 axis flattens an idle machine into a line on the floor.
        chart = health_view.chart([1, 2, 1, 3])
        self.assertEqual((chart["axis_low"], chart["axis_high"]), ("1%", "3%"))
        self.assertEqual(chart["last_text"], "now 3%")

    def test_a_flat_line_still_gets_an_axis_with_height(self):
        chart = health_view.chart([4, 4, 4])
        self.assertTrue(chart["has_line"])
        self.assertLess(chart["low"], chart["high"])

    def test_the_chart_names_what_it_plots_and_what_the_last_point_is(self):
        self.assertIn("CPU", health_view.chart([1, 2], "en")["title"])
        self.assertEqual(health_view.chart([1, 2], "ar")["last_text"], "دلوقتي 2%")

    def test_a_sample_that_is_not_a_number_is_not_a_point(self):
        self.assertEqual(health_view.chart([1, None, "x", True, 2])["points"], [1.0, 2.0])


class ScreenTests(unittest.TestCase):
    def test_an_empty_history_says_so_instead_of_showing_a_line(self):
        screen = health_view.screen({}, history=health_view.History(), language="en")
        self.assertEqual(screen["history_line"], "No samples yet.")
        self.assertEqual(screen["samples"], 0)
        self.assertIsNone(screen["history"]["cpu_percent"])

    def test_the_history_line_counts_the_samples_it_really_took(self):
        history = health_view.History()
        for value in (10, 20):
            history.add({"cpu_percent": value, "memory_percent": 40})
        screen = health_view.screen({}, history=history, language="en")
        self.assertEqual(screen["history_line"],
                         "Sampled while this page was open: 2 samples")
        self.assertEqual(screen["history"]["cpu_percent"]["high"], 20)
        self.assertEqual(screen["history"]["memory_percent"]["low"], 40)

    def test_one_sample_is_a_sentence_not_a_plural(self):
        history = health_view.History()
        history.add({"cpu_percent": 5})
        self.assertEqual(health_view.screen({}, history=history, language="en")["history_line"],
                         "One sample so far.")
        self.assertEqual(health_view.screen({}, history=history, language="ar")["history_line"],
                         "اتقريت قراءة واحدة والصفحة مفتوحة")

    def test_the_arabic_count_is_a_plural_from_three_up(self):
        history = health_view.History()
        for _ in range(4):
            history.add({"cpu_percent": 5})
        self.assertEqual(health_view.screen({}, history=history, language="ar")["history_line"],
                         "اتقريت 4 قراءات والصفحة مفتوحة")

    def test_the_screen_carries_the_chart_of_the_samples_it_took(self):
        history = health_view.History()
        for value in (2, 5, 3):
            history.add({"cpu_percent": value})
        chart = health_view.screen({}, history=history, language="en")["chart"]
        self.assertTrue(chart["has_line"])
        self.assertEqual(chart["high"], 5)

    def test_the_page_names_where_its_numbers_came_from(self):
        screen = health_view.screen({}, language="ar")
        self.assertEqual(screen["source"], "نفس الموديول اللي بيقرأ منه الشريط، وبيتقري كل ثانية.")
        self.assertEqual(len(screen["rows"]), 4)

    def test_the_battery_is_unknown_until_the_machine_says(self):
        self.assertIsNone(health_view.screen({})["battery"])
        self.assertTrue(health_view.screen({"battery_percent": 80,
                                           "charging": True})["charging"])


if __name__ == "__main__":
    unittest.main()
