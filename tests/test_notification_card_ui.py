"""The notification card: what it shows, how loud, and where it sits."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import notification_plan as plan  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import notification_card_ui as ui  # noqa: E402

app = QApplication.instance() or QApplication([])


def notice(**kw):
    base = {"app": "التحديثات", "summary": "تحديث جاهز", "body": "أبو راوي ١.٤",
            "urgency": "normal", "actions": ("ثبّت الآن", "لاحقًا")}
    base.update(kw)
    return plan.Notification(**base)


class CardTests(unittest.TestCase):
    def test_a_card_needs_a_notification(self):
        with self.assertRaises(ValueError):
            ui.build({"app": "x"})

    def test_the_card_shows_the_app_the_summary_and_the_body(self):
        card = ui.build(notice())
        self.assertEqual(card.app.text(), "التحديثات")
        self.assertEqual(card.summary.text(), "تحديث جاهز")
        self.assertEqual(card.body.text(), "أبو راوي ١.٤")

    def test_a_notification_without_a_body_has_no_body_line(self):
        card = ui.build(notice(body=""))
        self.assertIsNone(card.body)

    def test_every_action_becomes_a_button_that_keeps_its_id(self):
        card = ui.build(notice())
        self.assertEqual([button.text() for button in card.actions], ["ثبّت الآن", "لاحقًا"])
        self.assertEqual([button.action_id for button in card.actions], ["ثبّت الآن", "لاحقًا"])

    def test_a_notification_without_actions_has_no_buttons(self):
        card = ui.build(notice(actions=()))
        self.assertEqual(card.actions, [])

    def test_the_strip_is_as_loud_as_the_urgency(self):
        for urgency, colour in (("low", ui.TONE_COLOUR["ok"]),
                                ("normal", ui.TONE_COLOUR["accent"]),
                                ("critical", ui.TONE_COLOUR["bad"])):
            with self.subTest(urgency=urgency):
                card = ui.build(notice(urgency=urgency))
                self.assertIn(colour, card.strip.styleSheet())

    def test_the_card_styles_its_own_buttons(self):
        card = ui.build(notice())
        self.assertIn("#NoticeAction{", card.styleSheet())
        self.assertIn("#NoticeAction:hover", card.styleSheet())


class PlacementTests(unittest.TestCase):
    def test_the_card_sits_above_the_bar(self):
        x, y = ui.place((360, 120), (900, 640), (200, 600, 500, 46))
        self.assertEqual(y, 600 - 120 - ui.MARGIN)

    def test_the_card_lines_up_with_the_end_of_the_bar(self):
        x, _y = ui.place((360, 120), (900, 640), (200, 600, 500, 46))
        self.assertEqual(x, 200 + 500 - 360)

    def test_the_card_never_leaves_the_window(self):
        x, y = ui.place((360, 120), (400, 200), (390, 10, 400, 46))
        self.assertGreaterEqual(x, ui.MARGIN)
        self.assertGreaterEqual(y, ui.MARGIN)

    def test_a_size_that_is_not_a_pair_is_refused(self):
        with self.assertRaises(ValueError):
            ui.place((360,), (900, 640), (0, 0, 10, 10))

    def test_a_bar_that_is_not_four_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            ui.place((360, 120), (900, 640), (0, 0, 10))


if __name__ == "__main__":
    unittest.main()
