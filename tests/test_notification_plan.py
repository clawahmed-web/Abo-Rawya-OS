"""How a notification reads on the bar, and when it may interrupt."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import notification_plan as owner  # noqa: E402


def note(app="Discord", summary="Ahmed sent a message", **kwargs):
    return owner.Notification(app=app, summary=summary, **kwargs)


class NotificationTests(unittest.TestCase):
    def test_a_notification_needs_an_app_and_a_summary(self):
        for bad in (dict(app="", summary="x"), dict(app="x", summary="   ")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.Notification(**bad)

    def test_the_urgency_must_be_known(self):
        with self.assertRaises(ValueError):
            note(urgency="shouty")

    def test_the_replaces_id_is_a_whole_number(self):
        for bad in (-1, 1.5, "3", True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    note(replaces_id=bad)

    def test_actions_are_text(self):
        with self.assertRaises(ValueError):
            note(actions=(1,))


class LineTests(unittest.TestCase):
    def test_the_line_names_the_app_then_the_summary(self):
        self.assertEqual(owner.line(note()), "Discord: Ahmed sent a message")

    def test_a_long_line_is_cut_with_a_mark_not_dropped(self):
        line = owner.line(note(summary="x" * 200), most=20)
        self.assertLessEqual(len(line), 20)
        self.assertTrue(line.endswith("…"))

    def test_the_length_is_checked(self):
        with self.assertRaises(ValueError):
            owner.line(note(), most=0)
        with self.assertRaises(ValueError):
            owner.line("not a notification")


class ToneTests(unittest.TestCase):
    def test_the_urgency_sets_the_tone(self):
        self.assertEqual(owner.tone(note(urgency="low")), "ok")
        self.assertEqual(owner.tone(note(urgency="normal")), "accent")
        self.assertEqual(owner.tone(note(urgency="critical")), "bad")


class KeepTests(unittest.TestCase):
    def test_the_newest_come_first(self):
        kept = owner.keep([note(summary="one"), note(summary="two"), note(summary="three")], 2)
        self.assertEqual([n.summary for n in kept], ["three", "two"])

    def test_one_per_app_and_summary(self):
        kept = owner.keep([note(summary="same"), note(summary="same"), note(summary="other")])
        self.assertEqual(len(kept), 2)

    def test_the_limit_is_checked(self):
        with self.assertRaises(ValueError):
            owner.keep([note()], 0)
        with self.assertRaises(ValueError):
            owner.keep("notes")


class InterruptTests(unittest.TestCase):
    def test_only_a_critical_notification_interrupts(self):
        self.assertTrue(owner.may_interrupt(note(urgency="critical")))
        self.assertFalse(owner.may_interrupt(note(urgency="normal")))
        self.assertFalse(owner.may_interrupt(note(urgency="low")))

    def test_quiet_wins_over_critical(self):
        self.assertFalse(owner.may_interrupt(note(urgency="critical"), quiet=True))

    def test_quiet_must_be_yes_or_no(self):
        with self.assertRaises(ValueError):
            owner.may_interrupt(note(), quiet="yes")


class ReplaceTests(unittest.TestCase):
    def test_a_replacement_is_recognised(self):
        self.assertTrue(owner.replaces(note(replaces_id=7), [7, 9]))
        self.assertFalse(owner.replaces(note(replaces_id=8), [7, 9]))
        self.assertFalse(owner.replaces(note(), [7, 9]))

    def test_open_ids_are_a_collection(self):
        with self.assertRaises(ValueError):
            owner.replaces(note(), 7)


if __name__ == "__main__":
    unittest.main()
