"""The mascot stops for a game or an incognito window, and the owner's pause wins.

Every answer here is `pause_rules` read back, so the two modules can never disagree:
the tests that used to be able to disagree are kept below as the conflict cases.
"""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import mascot_pause as pause  # noqa: E402
import pause_rules as rules  # noqa: E402


class RunningTests(unittest.TestCase):
    def test_no_signals_means_running(self):
        self.assertFalse(pause.state()["paused"])

    def test_no_signals_means_observations_are_allowed(self):
        self.assertTrue(pause.observations_allowed())

    def test_a_false_signal_does_not_pause(self):
        self.assertFalse(pause.state({"game": False})["paused"])

    def test_the_running_line_says_so(self):
        self.assertEqual(pause.describe(pause.state()), pause.RUNNING)


class PausedTests(unittest.TestCase):
    def test_a_game_pauses_the_mascot(self):
        self.assertTrue(pause.state({"game": True})["paused"])

    def test_a_fullscreen_window_pauses_the_mascot(self):
        self.assertEqual(pause.state({"fullscreen": True})["reasons"], [pause.FULLSCREEN])

    def test_a_focus_session_pauses_the_mascot(self):
        self.assertEqual(pause.state({"focus": True})["reasons"], [pause.FOCUS])

    def test_an_incognito_window_pauses_the_mascot(self):
        self.assertEqual(pause.state({"incognito": True})["reasons"], [pause.INCOGNITO])

    def test_the_owner_pause_alone_pauses_the_mascot(self):
        self.assertEqual(pause.state({"manual": True})["reasons"], [pause.MANUAL])

    def test_two_signals_are_both_named(self):
        self.assertEqual(pause.state({"game": True, "focus": True})["reasons"],
                         [pause.GAME, pause.FOCUS])


class ManualTests(unittest.TestCase):
    def test_the_owner_pause_comes_first(self):
        self.assertEqual(pause.state({"game": True, "manual": True})["reasons"], [pause.MANUAL])

    def test_the_owner_pause_hides_the_automatic_reasons(self):
        self.assertNotIn(pause.GAME, pause.state({"game": True, "manual": True})["reasons"])

    def test_only_the_owner_lifts_his_own_pause(self):
        self.assertEqual(pause.resume_when({"manual": True}), [pause.MANUAL])

    def test_the_owner_pause_says_it_is_his(self):
        self.assertIn(pause.MANUAL_LINE, pause.describe(pause.state({"manual": True})))


class ObservationTests(unittest.TestCase):
    def test_a_paused_mascot_notices_nothing(self):
        self.assertFalse(pause.state({"game": True})["observations"])

    def test_incognito_stops_the_observations(self):
        self.assertFalse(pause.observations_allowed({"incognito": True}))

    def test_the_answer_says_observations_are_off(self):
        self.assertFalse(pause.state({"fullscreen": True})["observations"])


class SecurityTests(unittest.TestCase):
    def test_a_pause_never_stops_the_security_side(self):
        answer = pause.state({"game": True})
        for name in pause.ALWAYS_ON:
            self.assertIn(name, answer["still_running"])

    def test_the_owner_pause_does_not_stop_the_security_side_either(self):
        answer = pause.state({"manual": True})
        self.assertIn("scans", answer["still_running"])


class ResumeTests(unittest.TestCase):
    def test_the_mascot_returns_when_the_game_ends(self):
        self.assertEqual(pause.resume_when({"game": True}), [pause.GAME])

    def test_nothing_to_clear_when_running(self):
        self.assertEqual(pause.resume_when(), [])


class SignalTests(unittest.TestCase):
    def test_an_unknown_signal_is_refused(self):
        with self.assertRaises(ValueError):
            pause.state({"screensaver": True})

    def test_a_signal_must_be_a_boolean(self):
        with self.assertRaises(ValueError):
            pause.state({"game": "yes"})

    def test_signals_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            pause.state(["game"])


class DescribeTests(unittest.TestCase):
    def test_the_paused_line_names_the_reason(self):
        self.assertIn("لعبة", pause.describe(pause.state({"game": True})))

    def test_a_description_needs_an_answer(self):
        with self.assertRaises(ValueError):
            pause.describe({})


class UnifiedWithPauseRulesTests(unittest.TestCase):
    """The cases that used to disagree, kept so they cannot drift apart again."""

    def test_a_fullscreen_window_pauses_both(self):
        self.assertTrue(pause.state({"fullscreen": True})["paused"])
        self.assertTrue(rules.policy({"fullscreen": True})["paused"])

    def test_a_focus_session_pauses_both(self):
        self.assertTrue(pause.state({"focus": True})["paused"])
        self.assertTrue(rules.policy({"focus": True})["paused"])

    def test_the_owner_pause_pauses_both(self):
        self.assertTrue(pause.state({"manual": True})["paused"])
        self.assertTrue(rules.policy({"manual": True})["paused"])

    def test_the_owner_pause_and_a_game_agree_on_the_reason(self):
        self.assertEqual(pause.reasons({"manual": True, "game": True}), [pause.MANUAL])
        self.assertEqual(rules.policy({"manual": True, "game": True})["reasons"],
                         [rules.MANUAL])

    def test_the_two_modules_never_disagree_about_looking(self):
        cases = ({}, {"game": True}, {"incognito": True}, {"fullscreen": True},
                 {"focus": True}, {"manual": True}, {"game": True, "manual": True},
                 {"incognito": True, "game": True})
        for facts in cases:
            self.assertEqual(pause.observations_allowed(facts),
                             rules.policy(facts)["observe"], facts)

    def test_the_two_modules_never_disagree_about_being_paused(self):
        cases = ({}, {"game": True}, {"incognito": True}, {"fullscreen": True},
                 {"focus": True}, {"manual": True}, {"focus": True, "fullscreen": True})
        for facts in cases:
            self.assertEqual(pause.state(facts)["paused"],
                             rules.policy(facts)["paused"], facts)

    def test_incognito_still_leaves_only_sleeping_in_both(self):
        self.assertEqual(rules.allowed_motions(rules.policy({"incognito": True})),
                         rules.IDLE_ONLY)
        self.assertFalse(pause.observations_allowed({"incognito": True}))

    def test_the_security_side_is_reported_by_the_owner_module(self):
        for name in rules.ALWAYS_ON:
            self.assertIn(name, rules.policy({"game": True})["still_running"])
            self.assertIn(name, pause.state({"game": True})["still_running"])

    def test_an_unknown_signal_is_refused_by_both(self):
        with self.assertRaises(ValueError):
            pause.state({"screensaver": True})
        with self.assertRaises(ValueError):
            rules.policy({"screensaver": True})


if __name__ == "__main__":
    unittest.main()
