"""The installer's first step: the language, the region and the network, as data."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent
                       / "config/includes.chroot/usr/lib/abo-rawya"))

import install_locale  # noqa: E402


class TheLanguagesAreTheOnesTheProgramSpeaks(unittest.TestCase):
    def test_arabic_and_english_are_offered_and_arabic_is_right_to_left(self):
        offered = {one["code"]: one for one in install_locale.languages()}
        self.assertIn("ar", offered)
        self.assertIn("en", offered)
        self.assertTrue(offered["ar"]["rtl"])
        self.assertFalse(offered["en"]["rtl"])

    def test_every_offered_language_has_a_name_of_its_own(self):
        for one in install_locale.languages():
            self.assertTrue(one["name"].strip())
            self.assertNotEqual(one["name"], one["code"])


class TheRegionsComeFromTheMachinesOwnTable(unittest.TestCase):
    def test_a_zone_table_is_read_into_regions(self):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder) / "zone.tab"
            table.write_text("# comment\n"
                             "EG\t+3114+02956\tAfrica/Cairo\n"
                             "GB\t+513030-0000731\tEurope/London\n"
                             "EG\t+3114+02956\tAfrica/Cairo\n", encoding="utf-8")
            said = install_locale.regions(table)
        self.assertEqual(said["state"], "ok")
        self.assertEqual(said["regions"], ["Africa/Cairo", "Europe/London"])

    def test_a_missing_table_is_unknown_rather_than_invented(self):
        said = install_locale.regions("/no/such/zone.tab")
        self.assertEqual(said["state"], "unknown")
        self.assertEqual(said["regions"], [])
        self.assertTrue(said["reason"])

    def test_an_empty_table_is_unknown_too(self):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder) / "zone.tab"
            table.write_text("# only a comment\n", encoding="utf-8")
            said = install_locale.regions(table)
        self.assertEqual(said["state"], "unknown")


class TheNetworkIsReadNotGuessed(unittest.TestCase):
    def _machine(self, folder, interfaces):
        root = Path(folder) / "net"
        for name, operstate, carrier in interfaces:
            one = root / name
            one.mkdir(parents=True)
            (one / "operstate").write_text(operstate + "\n", encoding="utf-8")
            (one / "carrier").write_text(carrier + "\n", encoding="utf-8")
        return root

    def test_an_interface_that_is_up_with_a_carrier_is_a_connection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self._machine(folder, [("lo", "unknown", "1"), ("eth0", "up", "1")])
            said = install_locale.network(root)
        self.assertEqual(said["state"], "connected")
        self.assertEqual([one["name"] for one in said["interfaces"]], ["eth0"])

    def test_only_the_loopback_up_is_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self._machine(folder, [("lo", "unknown", "1")])
            said = install_locale.network(root)
        self.assertEqual(said["state"], "offline")
        self.assertEqual(said["interfaces"], [])

    def test_an_interface_up_without_a_carrier_is_not_a_connection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self._machine(folder, [("eth0", "up", "0")])
            said = install_locale.network(root)
        self.assertEqual(said["state"], "offline")

    def test_a_directory_that_cannot_be_read_is_unknown_not_offline(self):
        said = install_locale.network("/no/such/sys/class/net")
        self.assertEqual(said["state"], "unknown")
        self.assertTrue(said["reason"])


class TheStepWaitsForTheTwoChoicesOnly(unittest.TestCase):
    def test_a_language_and_a_region_finish_the_step(self):
        said = install_locale.step("ar", "Africa/Cairo", "connected")
        self.assertTrue(said["done"])
        self.assertEqual(said["missing"], [])
        self.assertFalse(said["offline_install"])

    def test_an_unknown_language_is_missing_not_defaulted(self):
        said = install_locale.step("fr", "Africa/Cairo", "connected")
        self.assertFalse(said["done"])
        self.assertEqual(said["missing"], ["language"])
        self.assertEqual(said["language"], "")

    def test_a_region_that_is_not_in_the_table_is_missing(self):
        said = install_locale.step("ar", "Mars/Olympus", "connected",
                                   known_regions=["Africa/Cairo"])
        self.assertEqual(said["missing"], ["region"])

    def test_an_empty_region_is_missing(self):
        said = install_locale.step("ar", "   ", "connected")
        self.assertEqual(said["missing"], ["region"])

    def test_offline_does_not_block_the_install(self):
        said = install_locale.step("ar", "Africa/Cairo", "offline")
        self.assertTrue(said["done"])
        self.assertTrue(said["offline_install"])

    def test_an_unknown_network_is_carried_as_unknown(self):
        said = install_locale.step("ar", "Africa/Cairo", "unknown")
        self.assertEqual(said["network"], "unknown")
        self.assertTrue(said["offline_install"])

    def test_a_network_state_nobody_defined_is_refused(self):
        with self.assertRaises(ValueError):
            install_locale.step("ar", "Africa/Cairo", "maybe")


if __name__ == "__main__":
    unittest.main()
