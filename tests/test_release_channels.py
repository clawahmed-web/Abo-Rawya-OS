"""A build climbs one channel at a time, and only when it meets that channel's rules."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import release_channels as channels


class QualifyTests(unittest.TestCase):
    def test_a_green_build_with_a_hash_enters_experimental(self):
        self.assertTrue(channels.qualifies(channels.build(), "experimental")["ok"])

    def test_experimental_accepts_an_unpublished_build(self):
        self.assertTrue(channels.qualifies(channels.build(published=False), "experimental")["ok"])

    def test_a_build_with_a_red_review_is_refused(self):
        answer = channels.qualifies(channels.build(green=False), "experimental")
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "reviews_not_green")

    def test_a_build_without_a_hash_is_refused(self):
        answer = channels.qualifies(channels.build(hashed=False), "experimental")
        self.assertEqual(answer["reason"], "no_hash")

    def test_beta_needs_the_build_to_be_published(self):
        answer = channels.qualifies(channels.build(published=False, channel="experimental"), "beta")
        self.assertEqual(answer["reason"], "not_published")

    def test_beta_accepts_a_build_coming_from_experimental(self):
        self.assertTrue(channels.qualifies(channels.build(channel="experimental"), "beta")["ok"])

    def test_beta_refuses_a_build_that_skipped_experimental(self):
        answer = channels.qualifies(channels.build(channel=""), "beta")
        self.assertEqual(answer["reason"], "wrong_step")

    def test_stable_accepts_only_a_beta_build(self):
        self.assertTrue(channels.qualifies(channels.build(channel="beta"), "stable")["ok"])

    def test_stable_refuses_an_experimental_build(self):
        answer = channels.qualifies(channels.build(channel="experimental"), "stable")
        self.assertEqual(answer["reason"], "wrong_step")

    def test_an_unknown_channel_is_refused(self):
        self.assertEqual(channels.qualifies(channels.build(), "nightly")["reason"],
                         "unknown_channel")

    def test_the_refusals_are_in_arabic(self):
        for reason, message in channels.REFUSAL.items():
            self.assertTrue(any("\u0600" <= character <= "\u06ff" for character in message), reason)


class BookTests(unittest.TestCase):
    def setUp(self):
        self.book = channels.ChannelBook()

    def test_a_new_build_enters_experimental(self):
        answer = self.book.enter(channels.build())
        self.assertTrue(answer["entered"])
        self.assertEqual(self.book.in_channel("experimental"), "b1")

    def test_a_refused_build_is_not_recorded(self):
        self.book.enter(channels.build(green=False))
        self.assertEqual(self.book.in_channel("experimental"), "")

    def test_a_refusal_carries_the_message(self):
        answer = self.book.enter(channels.build(hashed=False))
        self.assertIn("بصمة", answer["message"])

    def test_promotion_moves_one_step(self):
        self.book.enter(channels.build())
        self.assertTrue(self.book.promote("b1")["entered"])
        self.assertEqual(self.book.where("b1"), "beta")

    def test_promotion_needs_the_previous_channel(self):
        self.book.enter(channels.build())
        answer = self.book.promote("b1", "stable")
        self.assertFalse(answer["entered"])
        self.assertEqual(answer["reason"], "wrong_step")

    def test_the_whole_climb_works(self):
        self.book.enter(channels.build())
        self.book.promote("b1")
        self.assertTrue(self.book.promote("b1")["entered"])
        self.assertEqual(self.book.in_channel("stable"), "b1")

    def test_a_build_cannot_leave_stable_upwards(self):
        self.book.enter(channels.build())
        self.book.promote("b1")
        self.book.promote("b1")
        self.assertFalse(self.book.promote("b1")["entered"])

    def test_the_history_keeps_every_move(self):
        self.book.enter(channels.build())
        self.book.promote("b1")
        self.assertEqual([move["channel"] for move in self.book.history("b1")],
                         ["experimental", "beta"])

    def test_an_unknown_build_cannot_be_promoted(self):
        with self.assertRaises(KeyError):
            self.book.promote("ghost")

    def test_the_report_shows_each_channel_and_its_hash(self):
        self.book.enter(channels.build())
        report = self.book.report()
        self.assertEqual(report["experimental"]["build"], "b1")
        self.assertEqual(report["experimental"]["hash"], "a" * 64)

    def test_an_empty_channel_reports_nothing(self):
        self.assertEqual(self.book.report()["stable"]["build"], "")

    def test_a_build_needs_an_id(self):
        with self.assertRaises(ValueError):
            self.book.enter({"version": "1.0"})


if __name__ == "__main__":
    unittest.main()
