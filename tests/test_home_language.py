"""The home page speaks the window's language, in every part of it."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import home_cards as cards_owner  # noqa: E402

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import home_cards_ui  # noqa: E402

app = QApplication.instance() or QApplication([])

CARDS = (cards_owner.Card("status", "Status", "system_status", "Open", order=1),)


class Cards(unittest.TestCase):
    def test_the_cards_are_named_in_the_language_asked_for(self):
        import hub_shell
        english = [card.title for card in hub_shell.cards("en")]
        arabic = [card.title for card in hub_shell.cards("ar")]
        self.assertEqual(english, ["System status", "Program", "Updates", "Trash"])
        # A button that clips its own words is worse than one that says less: every
        # action has to fit the narrowest card, measured, not eyeballed.
        from PyQt6.QtGui import QFontMetrics
        metrics = QFontMetrics(home_cards_ui.QPushButton().font())
        inner = home_cards_ui.MIN_CARD_WIDTH - 32 - 8
        for language in ("en", "ar"):
            for card in hub_shell.cards(language):
                self.assertLess(metrics.horizontalAdvance(card.action), inner,
                                "{} does not fit a card: {}".format(card.action, language))
        self.assertEqual(arabic, ["حالة النظام", "البرنامج", "التحديثات", "السلة"])
        self.assertNotEqual(english, arabic)

    def test_the_status_line_follows_the_language_too(self):
        import hub_shell
        import system_status
        real = system_status.read_status
        system_status.read_status = lambda: system_status.Status(
            memory_percent=17, uptime_seconds=3 * 3600, battery_percent=None)
        try:
            english = hub_shell._status_line("en")
            arabic = hub_shell._status_line("ar")
        finally:
            system_status.read_status = real
        self.assertIn("Memory 17%", english)
        self.assertIn("Up 3 h 0 m", english)
        self.assertIn("ذاكرة 17٪", arabic)
        self.assertIn("تشغيل 3 س 0 د", arabic)


class Panel(unittest.TestCase):
    def test_the_page_takes_the_language_it_is_given(self):
        readers = {"system_status": lambda: 1}
        arabic = home_cards_ui.CardsPanel(CARDS, readers, language="ar")
        english = home_cards_ui.CardsPanel(CARDS, readers, language="en")
        heads = [w.text() for w in arabic.findChildren(home_cards_ui.QLabel)
                 if w.objectName() == "H1"]
        self.assertIn("نظرة عامة", heads)
        self.assertEqual(arabic.language, "ar")
        self.assertEqual(english.language, "en")

    def test_the_page_does_not_force_a_direction_of_its_own(self):
        # The direction comes from the window, which takes it from the language:
        # an English window reads left to right and the page must not overrule it.
        panel = home_cards_ui.CardsPanel(CARDS, {"system_status": lambda: 1}, language="en")
        self.assertEqual(panel.layoutDirection(), Qt.LayoutDirection.LeftToRight)

    def test_a_missing_source_is_explained_in_the_page_language(self):
        arabic = home_cards_ui.CardsPanel(CARDS, {}, language="ar")
        english = home_cards_ui.CardsPanel(CARDS, {}, language="en")
        arabic_notes = [w.text() for w in arabic.findChildren(home_cards_ui.QLabel)]
        english_notes = [w.text() for w in english.findChildren(home_cards_ui.QLabel)]
        self.assertTrue(any("مفيش مصدر لسه" in text for text in arabic_notes))
        self.assertTrue(any("No source yet" in text for text in english_notes))


if __name__ == "__main__":
    unittest.main()
