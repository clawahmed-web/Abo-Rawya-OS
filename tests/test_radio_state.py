"""The radios are off only when the machine says they are blocked."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import radio_state as owner  # noqa: E402

RFKILL = """0: phy0: Wireless LAN
\tSoft blocked: no
\tHard blocked: no
1: hci0: Bluetooth
\tSoft blocked: yes
\tHard blocked: no
"""


class RfkillTests(unittest.TestCase):
    def test_both_radios_are_read_with_their_blocks(self):
        radios = owner.parse_rfkill(RFKILL)
        self.assertEqual([radio["name"] for radio in radios], ["Wireless LAN", "Bluetooth"])
        self.assertEqual(radios[0]["soft"], False)
        self.assertEqual(radios[1]["soft"], True)

    def test_an_empty_answer_lists_nothing(self):
        self.assertEqual(owner.parse_rfkill(""), [])
        self.assertEqual(owner.parse_rfkill("\n\n"), [])

    def test_an_answer_must_be_text(self):
        with self.assertRaises(ValueError):
            owner.parse_rfkill(None)

    def test_a_radio_blocked_in_hardware_is_off(self):
        radios = owner.parse_rfkill("0: phy0: Wireless LAN\n\tSoft blocked: no\n\tHard blocked: yes\n")
        self.assertTrue(owner.radio_off(radios[0]))

    def test_a_radio_blocked_in_software_is_off(self):
        radios = owner.parse_rfkill(RFKILL)
        self.assertTrue(owner.radio_off(radios[1]))

    def test_an_unblocked_radio_is_on(self):
        radios = owner.parse_rfkill(RFKILL)
        self.assertFalse(owner.radio_off(radios[0]))

    def test_a_radio_without_an_answer_is_unknown(self):
        radios = owner.parse_rfkill("0: phy0: Wireless LAN\n")
        self.assertIsNone(owner.radio_off(radios[0]))

    def test_a_radio_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            owner.radio_off("phy0")


class AllOffTests(unittest.TestCase):
    def test_everything_blocked_is_true(self):
        radios = [{"index": 0, "name": "a", "soft": True, "hard": False},
                  {"index": 1, "name": "b", "soft": False, "hard": True}]
        self.assertTrue(owner.all_off(radios))

    def test_one_working_radio_is_false(self):
        radios = [{"index": 0, "name": "a", "soft": True, "hard": False},
                  {"index": 1, "name": "b", "soft": False, "hard": False}]
        self.assertFalse(owner.all_off(radios))

    def test_one_unknown_makes_it_unknown(self):
        radios = [{"index": 0, "name": "a", "soft": True, "hard": False},
                  {"index": 1, "name": "b", "soft": None, "hard": None}]
        self.assertIsNone(owner.all_off(radios))

    def test_an_empty_list_is_not_a_yes(self):
        self.assertIsNone(owner.all_off([]))
        with self.assertRaises(ValueError):
            owner.all_off("radios")


class NmcliTests(unittest.TestCase):
    def test_enabled_and_disabled_are_read(self):
        text = "WIFI-HW  WIFI     WWAN-HW  WWAN\nenabled  enabled  enabled  disabled\n"
        answer = owner.parse_nmcli_radio(text)
        self.assertTrue(answer["wifi"])
        self.assertFalse(answer["wwan"])
        self.assertTrue(answer["wifi-hw"])

    def test_a_word_it_does_not_know_is_unknown(self):
        text = "WIFI\nmaybe\n"
        self.assertIsNone(owner.parse_nmcli_radio(text)["wifi"])

    def test_a_short_answer_gives_nothing(self):
        self.assertEqual(owner.parse_nmcli_radio("WIFI\n"), {})
        self.assertEqual(owner.parse_nmcli_radio(""), {})


class DescribeTests(unittest.TestCase):
    def test_the_lines_say_which_radio_is_what(self):
        lines = owner.describe(owner.parse_rfkill(RFKILL))
        self.assertIn("Wireless LAN: شغّال", lines)
        self.assertIn("Bluetooth: مقفول", lines)

    def test_a_radio_needs_a_name(self):
        with self.assertRaises(ValueError):
            owner.describe([{"soft": True}])


if __name__ == "__main__":
    unittest.main()
