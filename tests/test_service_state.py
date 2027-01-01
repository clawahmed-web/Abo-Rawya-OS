"""A switch only reads off when the machine says the service is stopped."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import service_state as owner  # noqa: E402


class StateTests(unittest.TestCase):
    def test_the_stopped_words_read_off(self):
        for word in ("inactive", "failed", "not-found"):
            with self.subTest(word=word):
                self.assertEqual(owner.state_from(word), "off")

    def test_the_running_word_reads_on(self):
        self.assertEqual(owner.state_from("active"), "on")
        self.assertEqual(owner.state_from("ACTIVE\n"), "on")

    def test_a_service_between_states_never_reads_off(self):
        for word in ("activating", "deactivating", "reloading", "maintenance", "unknown"):
            with self.subTest(word=word):
                self.assertEqual(owner.state_from(word), owner.UNKNOWN)

    def test_an_empty_or_junk_answer_is_unknown(self):
        self.assertEqual(owner.state_from(""), owner.UNKNOWN)
        self.assertEqual(owner.state_from("   \n"), owner.UNKNOWN)
        self.assertEqual(owner.state_from("something else entirely"), owner.UNKNOWN)

    def test_an_answer_must_be_text(self):
        with self.assertRaises(ValueError):
            owner.state_from(None)


class SwitchTests(unittest.TestCase):
    def test_a_stopped_service_may_read_off(self):
        entry = owner.switch("cups", "inactive")
        self.assertEqual(entry["state"], "off")
        self.assertTrue(entry["may_read_off"])
        self.assertFalse(entry["may_read_on"])

    def test_a_running_service_may_not_read_off(self):
        entry = owner.switch("cups", "active")
        self.assertFalse(entry["may_read_off"])
        self.assertTrue(entry["may_read_on"])

    def test_a_service_in_between_may_read_neither(self):
        entry = owner.switch("cups", "activating")
        self.assertFalse(entry["may_read_off"])
        self.assertFalse(entry["may_read_on"])

    def test_a_switch_needs_a_name(self):
        for bad in ("", "   ", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    owner.switch(bad, "active")

    def test_the_line_says_the_state_in_words(self):
        self.assertEqual(owner.describe(owner.switch("cups", "inactive")), "cups: متوقف")
        self.assertEqual(owner.describe(owner.switch("cups", "active")), "cups: شغّال")
        self.assertEqual(owner.describe(owner.switch("cups", "activating")), "cups: مش معروف")
        with self.assertRaises(ValueError):
            owner.describe({"service": "cups"})


class AllOffTests(unittest.TestCase):
    def test_everything_off_is_true(self):
        entries = [owner.switch("a", "inactive"), owner.switch("b", "failed")]
        self.assertTrue(owner.all_off(entries))

    def test_one_running_is_false(self):
        entries = [owner.switch("a", "inactive"), owner.switch("b", "active")]
        self.assertFalse(owner.all_off(entries))

    def test_one_unknown_makes_it_unknown(self):
        entries = [owner.switch("a", "inactive"), owner.switch("b", "activating")]
        self.assertIsNone(owner.all_off(entries))

    def test_an_empty_list_is_not_a_yes(self):
        self.assertIsNone(owner.all_off([]))
        with self.assertRaises(ValueError):
            owner.all_off("switches")


if __name__ == "__main__":
    unittest.main()
