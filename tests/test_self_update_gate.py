"""The cap on self-update, on its own: the owner's word, and nothing less."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import self_update_gate as gate


def request(**extra):
    body = {"version": "1.4", "channel": "stable", "current": "1.3", "owner_word": "1.4"}
    body.update(extra)
    return body


class WordTests(unittest.TestCase):
    def test_no_word_means_no_self_update(self):
        self.assertFalse(gate.gate(request(owner_word=""))["allowed"])

    def test_no_word_says_the_system_does_not_decide(self):
        self.assertIn("مفيش كلمة", gate.gate(request(owner_word=None))["reasons"][0])

    def test_a_word_with_spaces_around_it_still_counts(self):
        self.assertTrue(gate.gate(request(owner_word="  1.4  "))["allowed"])

    def test_a_general_approval_is_refused(self):
        self.assertFalse(gate.gate(request(owner_word="تمام اعمل"))["allowed"])

    def test_a_word_for_another_version_is_refused(self):
        self.assertFalse(gate.gate(request(owner_word="1.5"))["allowed"])

    def test_the_wrong_word_is_named(self):
        self.assertIn("1.5", gate.gate(request(owner_word="1.5"))["reasons"][0])

    def test_the_cap_says_the_owner_must_speak(self):
        self.assertTrue(gate.gate(request())["needs_owner_word"])

    def test_the_cap_line_exists_on_its_own(self):
        self.assertIn("كلمة", gate.cap_line())


class ChannelTests(unittest.TestCase):
    def test_a_stable_channel_needs_only_the_version(self):
        self.assertTrue(gate.gate(request(channel="stable"))["allowed"])

    def test_a_beta_channel_needs_the_channel_named(self):
        self.assertFalse(gate.gate(request(channel="beta"))["allowed"])

    def test_naming_the_channel_alongside_the_version_is_accepted(self):
        self.assertTrue(gate.gate(request(channel="beta", owner_word="1.4 beta"))["allowed"])

    def test_a_version_only_word_on_beta_says_the_channel_is_missing(self):
        answer = gate.gate(request(channel="beta"))
        self.assertIn("القناة", answer["reasons"][0])

    def test_an_experimental_channel_is_recognised(self):
        self.assertTrue(gate.gate(request(channel="experimental", owner_word="1.4 experimental"))["allowed"])

    def test_an_unknown_channel_is_refused(self):
        self.assertFalse(gate.gate(request(channel="nightly", owner_word="1.4 nightly"))["allowed"])

    def test_an_unknown_channel_says_so(self):
        self.assertIn("nightly", gate.gate(request(channel="nightly"))["reasons"][0])


class VersionTests(unittest.TestCase):
    def test_going_backwards_is_refused(self):
        self.assertFalse(gate.gate(request(version="1.2", current="1.3", owner_word="1.2"))["allowed"])

    def test_going_backwards_says_rollback_is_a_different_path(self):
        answer = gate.gate(request(version="1.2", current="1.3", owner_word="1.2"))
        self.assertIn("الرجوع", answer["reasons"][0])

    def test_the_same_version_is_allowed_here(self):
        self.assertTrue(gate.gate(request(version="1.3", current="1.3", owner_word="1.3"))["allowed"])

    def test_a_newer_minor_is_allowed(self):
        self.assertTrue(gate.gate(request(version="1.4.1", current="1.4", owner_word="1.4.1"))["allowed"])

    def test_no_current_version_skips_the_downgrade_check(self):
        self.assertTrue(gate.gate(request(current=""))["allowed"])


class ReplayTests(unittest.TestCase):
    def test_a_word_already_used_for_that_version_is_refused(self):
        self.assertFalse(gate.gate(request(used_words=["1.4"]))["allowed"])

    def test_a_replayed_word_says_so(self):
        self.assertIn("استُخدمت", gate.gate(request(used_words=["1.4"]))["reasons"][0])

    def test_a_word_used_for_another_version_does_not_block(self):
        self.assertTrue(gate.gate(request(used_words=["1.2"]))["allowed"])

    def test_no_history_means_no_replay(self):
        self.assertTrue(gate.gate(request())["allowed"])


class AnswerTests(unittest.TestCase):
    def test_an_allowed_answer_names_the_version(self):
        self.assertIn("1.4", gate.gate(request())["line"])

    def test_an_allowed_answer_carries_the_channel(self):
        self.assertEqual(gate.gate(request())["channel"], "stable")

    def test_a_refused_answer_has_no_word(self):
        self.assertEqual(gate.gate(request(owner_word=""))["word"], "")

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            gate.describe(None)

    def test_a_non_dict_request_is_refused(self):
        with self.assertRaises(ValueError):
            gate.gate("1.4")

    def test_is_allowed_is_false_for_junk(self):
        self.assertFalse(gate.is_allowed(None))
        self.assertFalse(gate.is_allowed({}))


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "self_update_gate.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get", "urlopen"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = gate.gate(request())
        second = gate.gate(request())
        self.assertEqual(first["allowed"], second["allowed"])

    def test_the_channels_come_from_the_manifest_module(self):
        self.assertEqual(gate.CHANNELS, ("stable", "beta", "experimental"))


if __name__ == "__main__":
    unittest.main()
