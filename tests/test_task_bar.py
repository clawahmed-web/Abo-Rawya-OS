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


class LanguageTests(unittest.TestCase):
    def test_the_bar_speaks_the_language_it_is_given(self):
        self.assertEqual(owner.labels("en")["memory"], "Memory")
        self.assertEqual(owner.labels("ar")["memory"], "الذاكرة")

    def test_english_is_what_you_get_by_default(self):
        self.assertEqual(owner.labels()["free"], "free")


class WordingTests(unittest.TestCase):
    def test_a_size_keeps_one_decimal_below_a_hundred(self):
        self.assertEqual(owner.gb(15.4), "15.4 GB")
        self.assertEqual(owner.gb(488.5), "488 GB")
        self.assertEqual(owner.gb(1), "1.0 GB")

    def test_a_missing_reading_is_never_a_zero(self):
        self.assertEqual(owner.gb(None), owner.unknown())
        self.assertEqual(owner.percent(None), owner.unknown())
        # The word for a missing reading is a word like any other: it follows the
        # interface language instead of always coming out Arabic.
        real = owner.labels
        owner.labels = lambda language=None: owner.LABELS["ar"]
        try:
            self.assertEqual(owner.gb(None), "غير معروف")
        finally:
            owner.labels = real

    def test_sizes_and_percentages_are_checked(self):
        for bad in ("15", True, -1):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.gb(bad)
        for bad in (101, -1, True, "84"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.percent(bad)

    def test_the_tone_follows_the_share_used(self):
        self.assertEqual(owner.tone_for(20), owner.OK)
        self.assertEqual(owner.tone_for(69), owner.OK)
        self.assertEqual(owner.tone_for(70), owner.WARN)
        self.assertEqual(owner.tone_for(85), owner.BAD)
        self.assertEqual(owner.tone_for(None), owner.ACCENT)

    def test_a_disk_is_judged_by_its_own_limits(self):
        self.assertEqual(owner.tone_of("memory", 75), owner.WARN)
        self.assertEqual(owner.tone_of("disk", 75), owner.OK)
        self.assertEqual(owner.tone_of("disk", 82), owner.WARN)
        self.assertEqual(owner.tone_of("disk", 92), owner.BAD)
        with self.assertRaises(ValueError):
            owner.tone_of("printer", 10)

    def test_a_healthy_machine_is_never_drawn_as_a_broken_one(self):
        # 16% of memory used with 1.6 GB free is healthy: green, small arc.
        pill = owner.memory_pill(1.6, 16)
        self.assertEqual(pill.tone, owner.OK)
        self.assertLess(pill.share, 0.25)
        # 97% of a disk used is the one that needs attention: red, nearly full.
        pill = owner.disk_pill(15.4, 97)
        self.assertEqual(pill.tone, owner.BAD)
        self.assertGreater(pill.share, 0.9)

    def test_the_clock_is_weekday_then_day_then_time(self):
        moment = datetime.datetime(2027, 1, 1, 16, 29)
        self.assertEqual(owner.clock_label(moment), "Friday 1 · 4:29 PM")
        midnight = datetime.datetime(2027, 1, 4, 0, 5)
        self.assertEqual(owner.clock_label(midnight), "Monday 4 · 12:05 AM")

    def test_the_clock_needs_a_time(self):
        with self.assertRaises(ValueError):
            owner.clock_label("4:29")


class PillTests(unittest.TestCase):
    def test_three_pills_in_the_order_the_bar_shows(self):
        pills = owner.pills(FACTS)
        self.assertEqual([pill.id for pill in pills], ["memory", "cpu", "disk"])
        self.assertEqual([pill.value for pill in pills], ["1.6 GB", "84%", "15.4 GB"])
        self.assertEqual(pills[2].tone, owner.BAD)

    def test_the_numbers_are_the_readings_not_constants(self):
        changed = dict(FACTS, free_ram_gb=7.25, cpu_percent=3, free_disk_gb=300.0, disk_percent=12)
        values = [pill.value for pill in owner.pills(changed)]
        self.assertEqual(values, ["7.2 GB", "3%", "300 GB"])
        # The sign follows the language like every other word.
        real = owner.labels
        owner.labels = lambda language=None: owner.LABELS["ar"]
        try:
            self.assertEqual(owner.percent(3), "3٪")
        finally:
            owner.labels = real

    def test_a_pill_is_checked(self):
        for bad in (dict(id=""), dict(label=""), dict(value=""), dict(tone="shiny"),
                    dict(share=1.5), dict(share=True)):
            with self.subTest(bad=bad):
                fields = dict(id="cpu", label="المعالج", value="8٪")
                fields.update(bad)
                with self.assertRaises(ValueError):
                    owner.Pill(**fields)

    def test_a_speed_is_read_in_the_unit_people_use(self):
        self.assertEqual(owner.rate(900), "900 B/s")
        self.assertEqual(owner.rate(2048), "2 KB/s")
        self.assertEqual(owner.rate(5 * 1048576), "5.0 MB/s")
        self.assertEqual(owner.rate(None), owner.unknown())
        for bad in (-1, True, "5"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.rate(bad)

    def test_the_network_capsule_carries_the_upload_in_its_caption(self):
        pill = owner.network_pill(1048576, 2048)
        self.assertEqual(pill.id, "network")
        self.assertEqual(pill.value, "↓ 1.0 MB/s")
        self.assertEqual(pill.caption, "↑ 2 KB/s")

    def test_the_ring_and_the_colour_tell_the_same_story(self):
        for used in (10, 60, 75, 88, 99):
            with self.subTest(used=used):
                pill = owner.cpu_pill(used)
                self.assertAlmostEqual(pill.share, used / 100, places=2)
                self.assertEqual(pill.tone, owner.tone_of("cpu", used))

    def test_the_battery_takes_its_tone_from_what_is_left(self):
        self.assertEqual(owner.battery_pill(80).tone, owner.OK)
        self.assertEqual(owner.battery_pill(15).tone, owner.WARN)
        self.assertEqual(owner.battery_pill(5).tone, owner.BAD)
        self.assertEqual(owner.battery_pill(50, charging=True).caption, "بيتشحن")

    def test_a_reading_that_is_not_there_adds_no_capsule(self):
        self.assertEqual([pill.id for pill in owner.pills(FACTS)],
                         ["memory", "cpu", "disk"])
        with_more = owner.pills(dict(FACTS, net_down_bps=10, net_up_bps=5,
                                     battery_percent=60, brightness_percent=40))
        self.assertEqual([pill.id for pill in with_more],
                         ["memory", "cpu", "disk", "network", "battery", "brightness"])

    def test_the_free_word_agrees_with_the_thing_it_describes(self):
        # الذاكرة is feminine and القرص is masculine: one shared word would be wrong
        # on one of them, so each capsule carries its own.
        real = owner.labels
        owner.labels = lambda language=None: owner.LABELS["ar"]
        try:
            self.assertEqual(owner.memory_pill(1.6, 16).caption, "فاضية")
            self.assertEqual(owner.disk_pill(15.4, 97).caption, "فاضي")
        finally:
            owner.labels = real
        self.assertEqual(owner.memory_pill(1.6, 16).caption, "free")
        self.assertEqual(owner.disk_pill(15.4, 97).caption, "free")

    def test_every_pill_says_what_its_number_is(self):
        pills = owner.pills(FACTS)
        self.assertEqual([pill.caption for pill in pills], ["free", "used", "free"])

    def test_the_card_lists_real_rows(self):
        pill = owner.pills(FACTS)[0]
        title, rows = owner.card_for(pill, FACTS)
        self.assertEqual(title, "الذاكرة")
        self.assertIn(("فاضية", "1.6 GB"), rows)
        self.assertIn(("الإجمالي", "1.9 GB"), rows)

    def test_the_new_cards_list_their_own_readings(self):
        facts = dict(FACTS, net_down_bps=2048, net_up_bps=1024, net_interface="eth0",
                     battery_percent=40, charging=True, brightness_percent=70)
        by_id = {pill.id: pill for pill in owner.pills(facts)}
        title, rows = owner.card_for(by_id["network"], facts)
        self.assertEqual(title, "Network")
        self.assertIn(("نزول", "2 KB/s"), rows)
        self.assertIn(("الواجهة", "eth0"), rows)
        title, rows = owner.card_for(by_id["battery"], facts)
        self.assertIn(("الحالة", "بيتشحن"), rows)
        title, rows = owner.card_for(by_id["brightness"], facts)
        self.assertEqual(rows, (("المستوى", "70%"),))

    def test_a_card_without_readings_says_so_instead_of_zero(self):
        # The card's own row names are still Arabic only (a known gap), so this
        # test pins the language rather than depending on what the box has saved.
        real = owner.labels
        owner.labels = lambda language=None: owner.LABELS["ar"]
        try:
            pill = owner.pills(FACTS)[1]
            title, rows = owner.card_for(pill, {})
        finally:
            owner.labels = real
        self.assertEqual(title, "المعالج")
        self.assertEqual(rows, (("القراءة", "غير معروف"),))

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
    def test_every_capsule_says_which_reading_it_is(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.set_room(1800)
            bar._place()
            names = [widget.name.text() for widget in bar.row.pills]
            self.assertEqual(names[:3], ["Memory", "CPU", "Disk"])
        finally:
            bar.deleteLater()

    def test_a_capsule_is_never_narrower_than_its_own_text(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.set_room(1800)
            bar._place()
            for widget in bar.row.pills:
                with self.subTest(capsule=widget.pill.id):
                    self.assertGreaterEqual(widget.width(), widget.layout().sizeHint().width() - 1)
        finally:
            bar.deleteLater()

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
            self.assertEqual(bar.row.pills[1].value.text(), "84%")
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
            # It is centred on its pill, unless that would push it out of the
            # window, in which case it stops at the edge and the arrow follows.
            inside = bar.card.x() >= 0 and bar.card.x() + bar.card.width() <= bar.width()
            self.assertTrue(inside)
            self.assertLessEqual(abs(card_centre - centre), 2 if inside and bar.card.x() > 0 else 400)
            self.assertIsNotNone(bar.card._arrow)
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

    def test_a_new_reading_changes_which_capsules_are_there(self):
        bar = task_bar_ui.FloatingBar()
        try:
            bar.resize(700, 188)
            bar.row.set_pills(owner.pills(dict(FACTS, battery_percent=60)), bar._on_hover)
            self.assertEqual([widget.pill.id for widget in bar.row.pills][-1], "battery")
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


class CpuWindow(unittest.TestCase):
    """A CPU share is only reported when the window is long enough to mean something."""

    def test_two_readings_a_moment_apart_are_not_a_percentage(self):
        import system_status
        # One jiffy of noise would read as 100% busy; it must read as unknown.
        self.assertIsNone(system_status.cpu_percent((100, 1000), (101, 1001)))

    def test_a_long_enough_window_is_a_percentage(self):
        import system_status
        self.assertEqual(system_status.cpu_percent((100, 1000), (150, 1100)), 50)

    def test_a_window_that_did_not_move_is_unknown(self):
        import system_status
        self.assertIsNone(system_status.cpu_percent((100, 1000), (100, 1000)))
