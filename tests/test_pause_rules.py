"""The mascot keeps still during a game, and sees nothing in incognito."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import pause_rules as rules


class ModeTests(unittest.TestCase):
    def test_nothing_on_is_the_normal_mode(self):
        self.assertEqual(rules.mode({"game": False, "incognito": False}), rules.NORMAL)

    def test_a_game_makes_the_playing_mode(self):
        self.assertEqual(rules.mode({"game": True}), rules.PLAYING)

    def test_incognito_wins_over_a_game(self):
        self.assertEqual(rules.mode({"game": True, "incognito": True}), rules.INCOGNITO)

    def test_missing_flags_mean_off(self):
        self.assertEqual(rules.mode({}), rules.NORMAL)

    def test_a_flag_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            rules.mode({"game": "maybe"})

    def test_facts_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            rules.mode(True)


class PolicyTests(unittest.TestCase):
    def test_normally_every_motion_is_open(self):
        self.assertEqual(rules.allowed_motions(rules.policy({})), rules.ALL_MOTIONS)

    def test_normally_the_mascot_may_look(self):
        self.assertTrue(rules.policy({})["observe"])

    def test_normally_the_mascot_may_notify(self):
        self.assertTrue(rules.policy({})["notify"])

    def test_a_game_leaves_only_quiet_motions(self):
        self.assertEqual(rules.allowed_motions(rules.policy({"game": True})),
                         rules.QUIET_MOTIONS)

    def test_a_game_stops_the_mascot_looking(self):
        self.assertFalse(rules.policy({"game": True})["observe"])

    def test_a_game_stops_notifications(self):
        self.assertFalse(rules.policy({"game": True})["notify"])

    def test_incognito_leaves_only_sleeping(self):
        self.assertEqual(rules.allowed_motions(rules.policy({"incognito": True})),
                         rules.IDLE_ONLY)

    def test_incognito_stops_the_mascot_looking(self):
        self.assertFalse(rules.policy({"incognito": True})["observe"])

    def test_incognito_stops_notifications(self):
        self.assertFalse(rules.policy({"incognito": True})["notify"])

    def test_a_game_pauses_the_mascot(self):
        self.assertTrue(rules.policy({"game": True})["paused"])

    def test_nothing_on_does_not_pause_the_mascot(self):
        self.assertFalse(rules.policy({})["paused"])


class MayTests(unittest.TestCase):
    def test_approaching_is_open_normally(self):
        self.assertTrue(rules.may(rules.policy({}), "approach"))

    def test_approaching_is_closed_during_a_game(self):
        self.assertFalse(rules.may(rules.policy({"game": True}), "approach"))

    def test_sleeping_is_open_during_a_game(self):
        self.assertTrue(rules.may(rules.policy({"game": True}), "sleep"))

    def test_hiding_is_closed_in_incognito(self):
        self.assertFalse(rules.may(rules.policy({"incognito": True}), "hide"))

    def test_looking_is_named_as_looking(self):
        self.assertFalse(rules.may(rules.policy({"incognito": True}), "look"))

    def test_capturing_is_named_as_capturing(self):
        self.assertFalse(rules.may(rules.policy({"game": True}), "capture"))

    def test_telling_is_named_as_telling(self):
        self.assertFalse(rules.may(rules.policy({"game": True}), "tell"))

    def test_something_the_mascot_does_not_do_is_refused(self):
        with self.assertRaises(ValueError):
            rules.may(rules.policy({}), "teleport")

    def test_a_policy_that_is_not_a_policy_is_refused(self):
        with self.assertRaises(ValueError):
            rules.may({"mode": "party"}, "sleep")

    def test_an_empty_action_is_refused(self):
        with self.assertRaises(ValueError):
            rules.may(rules.policy({}), "  ")


class ResumeTests(unittest.TestCase):
    def test_the_mascot_comes_back_when_the_game_closes(self):
        self.assertTrue(rules.resume({"game": False}))

    def test_the_mascot_stays_still_while_incognito_is_on(self):
        self.assertFalse(rules.resume({"incognito": True}))


class ExplainTests(unittest.TestCase):
    def test_a_pause_is_said_in_words(self):
        self.assertTrue(rules.explain({"game": True}).startswith("Paused:"))

    def test_being_active_is_said_in_words(self):
        self.assertTrue(rules.explain({}).startswith("Active:"))


if __name__ == "__main__":
    unittest.main()
