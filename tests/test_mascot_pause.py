"""The mascot stops for a game or an incognito window, and the owner's pause wins."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import mascot_pause as pause  # noqa: E402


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
        self.assertIn(pause.GAME, pause.describe(pause.state({"game": True})))

    def test_a_description_needs_an_answer(self):
        with self.assertRaises(ValueError):
            pause.describe({})


if __name__ == "__main__":
    unittest.main()
