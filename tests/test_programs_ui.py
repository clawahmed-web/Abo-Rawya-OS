"""The programs window draws what the view model decided, and adds no words."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import programs_view as view  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication, QPushButton
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import programs_ui as ui  # noqa: E402

app = QApplication.instance() or QApplication([])


def row(name, state, **extra):
    out = {"name": name, "state": state}
    out.update(extra)
    return out


def screen(*rows):
    return view.screen(list(rows))


class Header(unittest.TestCase):
    def test_the_header_is_the_one_the_view_model_wrote(self):
        built = ui.build(screen(row("firefox", "installed"), row("inkscape", "unknown")))
        self.assertEqual(built.header.text(), "2 programs — 1 installed — 1 unknown")

    def test_the_screen_reads_right_to_left(self):
        built = ui.build(screen(row("firefox", "installed")))
        from PyQt6.QtCore import Qt
        self.assertEqual(built.layoutDirection(), Qt.LayoutDirection.RightToLeft)


class Rows(unittest.TestCase):
    def test_one_widget_per_row_in_the_order_that_was_given(self):
        built = ui.build(screen(row("zsh", "installed"), row("abc", "missing"), row("m", "available")))
        self.assertEqual([w.name_label.text() for w in built.rows], ["zsh", "abc", "m"])

    def test_the_label_is_shown_as_given_not_recomputed(self):
        built = ui.build({
            "header": "سطر",
            "rows": [{"name": "x", "state": "installed", "label": "كلمة من الموديل", "tone": "ok"}],
        })
        self.assertEqual(built.rows[0].state_label.text(), "كلمة من الموديل")

    def test_every_tone_gets_its_colour(self):
        for state, tone in (("installed", "ok"), ("available", "warn"), ("unknown", "neutral")):
            built = ui.build(screen(row("x", state)))
            self.assertEqual(built.rows[0].row["tone"], tone)
            self.assertIn(ui.TONE[tone], built.rows[0].dot.styleSheet())

    def test_a_tone_nobody_defined_falls_back_to_grey(self):
        built = ui.build({
            "header": "سطر",
            "rows": [{"name": "x", "state": "unknown", "label": "مش معروف", "tone": "purple"}],
        })
        self.assertIn(ui.FALLBACK_TONE, built.rows[0].dot.styleSheet())

    def test_the_reason_travels_to_the_row_that_has_one(self):
        built = ui.build(screen(row("x", "unknown", reason="الأمر ما رجعش إجابة"),
                               row("y", "installed")))
        self.assertEqual(built.rows[0].dot.toolTip(), "الأمر ما رجعش إجابة")
        self.assertEqual(built.rows[1].dot.toolTip(), "")

    def test_an_empty_list_is_a_header_and_no_rows(self):
        built = ui.build(screen())
        self.assertEqual(built.header.text(), "0 programs")
        self.assertEqual(built.rows, [])


class ItDoesNotAct(unittest.TestCase):
    def test_the_reading_holds_no_button_at_all(self):
        built = ui.build(screen(row("firefox", "installed"), row("gimp", "available")))
        self.assertEqual(built.findChildren(QPushButton), [])

    def test_something_that_is_not_a_screen_is_refused(self):
        for bad in ({}, {"header": "سطر"}, {"rows": []}, "screen"):
            with self.assertRaises(ValueError):
                ui.build(bad)

    def test_the_counts_come_from_the_view_model_not_from_counting_widgets(self):
        built = ui.build(screen(row("a", "installed"), row("b", "installed")))
        self.assertEqual(built.view["counts"]["installed"], 2)
        self.assertEqual(len(built.rows), 2)


if __name__ == "__main__":
    unittest.main()
