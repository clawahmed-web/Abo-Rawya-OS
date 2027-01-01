"""One card per program: a source beside every field, and unknown said plainly."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import program_status as status  # noqa: E402


def installed():
    return {"package": "curl", "state": status.INSTALLED, "reason": ""}


def available():
    return {"package": "wine", "state": status.AVAILABLE, "reason": ""}


class CardTests(unittest.TestCase):
    def test_an_installed_program_is_sourced_from_dpkg(self):
        card = status.card(installed())
        self.assertEqual(card["fields"]["source"]["value"], status.SOURCE_DPKG)

    def test_an_available_program_is_sourced_from_the_metadata(self):
        card = status.card(available())
        self.assertEqual(card["fields"]["source"]["value"], status.SOURCE_APT)

    def test_the_state_comes_from_the_module_that_decided_it(self):
        self.assertEqual(status.card(installed())["fields"]["state"]["source"],
                         status.SOURCE_DPKG)

    def test_every_required_field_is_present(self):
        card = status.card(installed())
        for name in status.REQUIRED_FIELDS:
            self.assertIn(name, card["fields"])

    def test_a_value_with_its_source_is_kept(self):
        card = status.card(installed(), version="8.5.0", version_source="dpkg")
        self.assertEqual(card["fields"]["version"], {"value": "8.5.0", "source": "dpkg"})

    def test_a_value_without_a_source_is_refused(self):
        with self.assertRaises(ValueError):
            status.card(installed(), version="8.5.0")

    def test_an_empty_source_is_refused(self):
        with self.assertRaises(ValueError):
            status.card(installed(), signature="sig", signature_source="   ")

    def test_a_missing_optional_field_is_written_as_unknown(self):
        self.assertEqual(status.card(installed())["fields"]["version"]["value"],
                         status.UNKNOWN_VALUE)

    def test_a_missing_optional_field_carries_a_reason(self):
        self.assertTrue(status.card(installed())["fields"]["version"]["source"].strip())

    def test_the_unknown_fields_are_listed(self):
        self.assertEqual(status.card(installed())["unknown"],
                         ["version", "signature", "dependencies"])

    def test_a_card_with_every_field_is_complete(self):
        card = status.card(installed(), version="1", version_source="dpkg",
                           signature="good", signature_source="dpkg-deb",
                           dependencies="libc6", dependencies_source="dpkg")
        self.assertTrue(card["complete"])

    def test_a_card_missing_a_field_is_not_complete(self):
        self.assertFalse(status.card(installed())["complete"])

    def test_the_unknown_list_is_empty_when_nothing_is_missing(self):
        card = status.card(installed(), version="1", version_source="dpkg",
                           signature="good", signature_source="dpkg-deb",
                           dependencies="libc6", dependencies_source="dpkg")
        self.assertEqual(card["unknown"], [])

    def test_a_program_that_is_not_a_result_is_refused(self):
        with self.assertRaises(ValueError):
            status.card("curl")

    def test_an_unknown_state_is_refused_rather_than_guessed(self):
        with self.assertRaises(ValueError):
            status.card({"package": "curl", "state": "maybe"})

    def test_a_program_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            status.card({"state": status.INSTALLED})

    def test_a_not_installed_program_is_sourced_from_the_metadata(self):
        card = status.card({"package": "wine", "state": status.NOT_INSTALLED})
        self.assertEqual(card["fields"]["source"]["value"], status.SOURCE_APT)

    def test_an_unknown_program_has_no_source_and_is_refused(self):
        with self.assertRaises(ValueError):
            status.card({"package": "wine", "state": status.UNKNOWN})

    def test_the_card_keeps_the_package_name(self):
        self.assertEqual(status.card(installed())["package"], "curl")

    def test_the_card_never_invents_a_version(self):
        self.assertNotIn("8", str(status.card(installed())["fields"]["version"]))


class DescribeTests(unittest.TestCase):
    def test_the_line_names_the_program(self):
        self.assertIn("curl", status.describe_card(status.card(installed())))

    def test_the_line_counts_the_known_fields(self):
        card = status.card(installed(), version="1", version_source="dpkg")
        self.assertIn("4", status.describe_card(card))

    def test_a_description_needs_a_card(self):
        with self.assertRaises(ValueError):
            status.describe_card({})


if __name__ == "__main__":
    unittest.main()
