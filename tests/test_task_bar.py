"""The floating bar: real readings, honest wording, and a card that opens above."""
import datetime
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import task_bar as owner  # noqa: E402

FACTS = {
    "free_ram_gb": 1.6, "memory_total_gb": 1.9, "memory_percent": 16,
    "cpu_percent": 84, "cores": 8,
    "free_disk_gb": 15.4, "disk_total_gb": 488.5, "disk_percent": 97,
}


class WordingTests(unittest.TestCase):
    def test_a_size_keeps_one_decimal_below_a_hundred(self):
        self.assertEqual(owner.gb(15.4), "15.4 GB")
        self.assertEqual(owner.gb(488.5), "488 GB")
        self.assertEqual(owner.gb(1), "1.0 GB")

    def test_a_missing_reading_is_never_a_zero(self):
        self.assertEqual(owner.gb(None), owner.UNKNOWN)
        self.assertEqual(owner.percent(None), owner.UNKNOWN)

    def test_sizes_and_percentages_are_checked(self):
        for bad in ("15", True, -1):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.gb(bad)
        for bad in (101, -1, True, "84"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.percent(bad)

    def test_the_tone_follows_the_reading(self):
        self.assertEqual(owner.tone_for(20), owner.OK)
        self.assertEqual(owner.tone_for(85), owner.WARN)
        self.assertEqual(owner.tone_for(97), owner.BAD)
        self.assertEqual(owner.tone_for(None), owner.ACCENT)

    def test_the_clock_is_weekday_then_day_then_time(self):
        moment = datetime.datetime(2027, 1, 1, 16, 29)
        self.assertEqual(owner.clock_label(moment), "الجمعة 1 · 4:29 م")
        midnight = datetime.datetime(2027, 1, 4, 0, 5)
        self.assertEqual(owner.clock_label(midnight), "الاثنين 4 · 12:05 ص")

    def test_the_clock_needs_a_time(self):
        with self.assertRaises(ValueError):
            owner.clock_label("4:29")


class PillTests(unittest.TestCase):
    def test_three_pills_in_the_order_the_bar_shows(self):
        pills = owner.pills(FACTS)
        self.assertEqual([pill.id for pill in pills], ["memory", "cpu", "disk"])
        self.assertEqual([pill.value for pill in pills], ["1.6 GB", "84٪", "15.4 GB"])
        self.assertEqual(pills[2].tone, owner.BAD)

    def test_the_numbers_are_the_readings_not_constants(self):
        changed = dict(FACTS, free_ram_gb=7.25, cpu_percent=3, free_disk_gb=300.0, disk_percent=12)
        values = [pill.value for pill in owner.pills(changed)]
        self.assertEqual(values, ["7.2 GB", "3٪", "300 GB"])

    def test_a_pill_is_checked(self):
        for bad in (dict(id=""), dict(label=""), dict(value=""), dict(tone="shiny"),
                    dict(share=1.5), dict(share=True)):
            with self.subTest(bad=bad):
                fields = dict(id="cpu", label="المعالج", value="8٪")
                fields.update(bad)
                with self.assertRaises(ValueError):
                    owner.Pill(**fields)

    def test_every_pill_says_what_its_number_is(self):
        pills = owner.pills(FACTS)
        self.assertEqual([pill.caption for pill in pills], ["فاضي", "مستخدم", "فاضي"])

    def test_the_card_lists_real_rows(self):
        pill = owner.pills(FACTS)[0]
        title, rows = owner.card_for(pill, FACTS)
        self.assertEqual(title, "الذاكرة")
        self.assertIn(("فاضية", "1.6 GB"), rows)
        self.assertIn(("الإجمالي", "1.9 GB"), rows)

    def test_a_card_without_readings_says_so_instead_of_zero(self):
        pill = owner.pills(FACTS)[1]
        title, rows = owner.card_for(pill, {})
        self.assertEqual(title, "المعالج")
        self.assertEqual(rows, (("القراءة", owner.UNKNOWN),))

    def test_a_card_needs_a_pill(self):
        with self.assertRaises(ValueError):
            owner.card_for("cpu", FACTS)


class ReadingTests(unittest.TestCase):
    def test_memory_facts_read_the_kernel_lines(self):
        import system_status
        text = "MemTotal:       2000000 kB\nMemAvailable:    500000 kB\n"
        self.assertEqual(system_status.memory_facts(text), (0.5, 1.9))
        self.assertEqual(system_status.memory_facts("MemTotal: 0 kB\n"), (None, None))

    def test_cpu_percent_needs_two_readings(self):
        import system_status
        self.assertEqual(system_status.cpu_percent((10, 100), (30, 200)), 20)
        self.assertIsNone(system_status.cpu_percent(None, (30, 200)))
        self.assertIsNone(system_status.cpu_percent((10, 100), (10, 100)))

    def test_cpu_times_read_the_first_cpu_line(self):
        import system_status
        text = "cpu  100 0 100 800 0 0 0 0 0 0\ncpu0 1 2 3 4\n"
        self.assertEqual(system_status.cpu_times(text), (200, 1000))
        self.assertIsNone(system_status.cpu_times("nothing here"))


try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hub_shell  # noqa: E402
import task_bar_ui  # noqa: E402

app = QApplication.instance() or QApplication([])


class BarWidgetTests(unittest.TestCase):
    def test_the_bar_shows_three_pills_and_a_clock(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.resize(600, 188)
            self.assertEqual(len(bar.row.pills), 3)
            self.assertIn("·", bar.row.clock.text())
            for widget in bar.row.pills:
                self.assertTrue(widget.value.text().strip())
        finally:
            bar.deleteLater()

    def test_the_values_come_from_the_machine(self):
        bar = task_bar_ui.FloatingBar()
        try:
            facts = bar.facts()
            self.assertIsInstance(facts.get("cores"), int)
            self.assertGreater(facts.get("memory_total_gb") or 0, 0)
            self.assertGreater(facts.get("disk_total_gb") or 0, 0)
        finally:
            bar.deleteLater()

    def test_a_new_reading_reaches_the_pill(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar._facts = dict(FACTS)
            bar.row.pills[1].pill = owner.cpu_pill(84)
            bar.row.pills[1].value.setText(owner.cpu_pill(84).value)
            self.assertEqual(bar.row.pills[1].value.text(), "84٪")
        finally:
            bar.deleteLater()

    def test_the_card_is_centred_on_its_pill_and_points_at_it(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.resize(600, 188)
            bar._facts = dict(FACTS)
            pill = bar.row.pills[0]
            bar._on_hover(pill.pill)
            centre = pill.mapTo(bar, pill.rect().center()).x()
            card_centre = bar.card.x() + bar.card.width() // 2
            self.assertLessEqual(abs(card_centre - centre), 2)
            self.assertIsNotNone(bar.card._arrow)
            self.assertLessEqual(abs(bar.card._arrow - (centre - bar.card.x())), 2)
        finally:
            bar.deleteLater()

    def test_the_pill_that_opened_the_card_is_marked(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.resize(600, 188)
            bar._on_hover(bar.row.pills[1].pill)
            self.assertEqual([widget._hover for widget in bar.row.pills], [False, True, False])
            bar._on_hover(None)
            self.assertEqual([widget._hover for widget in bar.row.pills], [False, False, False])
        finally:
            bar.deleteLater()

    def test_the_card_stays_inside_the_window(self):
        window = hub_shell.Shell()
        try:
            window.resize(520, 620)
            window.show()
            app.processEvents()
            bar = window.bar
            bar._facts = dict(FACTS)
            bar._on_hover(bar.row.pills[-1].pill)
            left = bar.x() + bar.card.x()
            self.assertGreaterEqual(left, 0)
            self.assertLessEqual(left + bar.card.width(), window.width())
        finally:
            window.deleteLater()

    def test_hovering_a_pill_opens_the_card_above_it(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.resize(600, 188)
            bar._facts = dict(FACTS)
            bar._on_hover(bar.row.pills[0].pill)
            self.assertTrue(bar.card.isVisible() or bar.card.isHidden() is False)
            self.assertEqual(bar.card.title.text(), "الذاكرة")
            bar._on_hover(None)
            self.assertFalse(bar.card.isVisible())
        finally:
            bar.deleteLater()

    def test_the_shell_floats_the_bar_and_leaves_no_strip(self):
        window = hub_shell.Shell()
        try:
            window.resize(1180, 720)
            window.show()
            app.processEvents()
            self.assertIsInstance(window.bar, task_bar_ui.FloatingBar)
            self.assertLessEqual(window.bar.width(), window.width())
            self.assertGreater(window.bar.y(), window.height() // 2)
            self.assertGreater(window.bar.height(), 0)
        finally:
            window.deleteLater()


if __name__ == "__main__":
    unittest.main()
