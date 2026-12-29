"""A package is accepted only when file, record and key agree."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import package_sign

KEY = "A1B2C3D4E5F60718293A4B5C6D7E8F9012345678"
OTHER = "FFFFEEEEDDDDCCCCBBBBAAAA9999888877776666"
DIGEST = "ab" * 32

ENTRY = {"name": "vim", "version": "9.0.1", "sha256": DIGEST}
GOOD = {"actual_sha256": DIGEST, "signature": "good", "key": KEY, "pinned": [KEY]}


def evidence(**changes):
    item = dict(GOOD)
    item.update(changes)
    return item


class NameTests(unittest.TestCase):
    def test_a_missing_name_is_refused(self):
        self.assertEqual(package_sign.verify({"version": "9"}, GOOD)["reason"], package_sign.NO_NAME)

    def test_a_blank_name_is_refused(self):
        self.assertEqual(package_sign.verify({"name": "  ", "version": "9"}, GOOD)["reason"], package_sign.NO_NAME)

    def test_a_missing_version_is_refused(self):
        self.assertEqual(package_sign.verify({"name": "vim", "sha256": DIGEST}, GOOD)["reason"],
                         package_sign.NO_VERSION)

    def test_a_name_is_trimmed(self):
        result = package_sign.verify({"name": " vim ", "version": " 9.0.1 ", "sha256": DIGEST}, GOOD)
        self.assertEqual(result["name"], "vim")
        self.assertEqual(result["version"], "9.0.1")

    def test_inputs_must_be_mappings(self):
        with self.assertRaises(ValueError):
            package_sign.verify(["vim"], GOOD)


class DigestTests(unittest.TestCase):
    def test_a_missing_recorded_digest_is_refused(self):
        self.assertEqual(package_sign.verify({"name": "vim", "version": "9"}, GOOD)["reason"],
                         package_sign.NO_DIGEST)

    def test_a_short_recorded_digest_is_refused(self):
        self.assertEqual(package_sign.verify({"name": "vim", "version": "9", "sha256": "abc"}, GOOD)["reason"],
                         package_sign.BAD_DIGEST)

    def test_a_missing_actual_digest_is_refused(self):
        self.assertEqual(package_sign.verify(ENTRY, evidence(actual_sha256=None))["reason"],
                         package_sign.NO_ACTUAL)

    def test_a_file_that_differs_from_the_record_is_refused(self):
        result = package_sign.verify(ENTRY, evidence(actual_sha256="cd" * 32))
        self.assertEqual(result["reason"], package_sign.DIGEST_MISMATCH)
        self.assertEqual(result["status"], "mismatch")

    def test_an_uppercase_digest_matches_the_lowercase_one(self):
        self.assertTrue(package_sign.verify(ENTRY, evidence(actual_sha256=DIGEST.upper()))["ok"])


class SignatureTests(unittest.TestCase):
    def test_an_unsigned_package_is_refused(self):
        result = package_sign.verify(ENTRY, evidence(signature="missing"))
        self.assertEqual(result["reason"], package_sign.NO_SIGNATURE)
        self.assertEqual(result["status"], "unsigned")

    def test_a_missing_signature_field_counts_as_unsigned(self):
        item = evidence()
        del item["signature"]
        self.assertEqual(package_sign.verify(ENTRY, item)["reason"], package_sign.NO_SIGNATURE)

    def test_a_bad_signature_is_refused(self):
        result = package_sign.verify(ENTRY, evidence(signature="bad"))
        self.assertEqual(result["reason"], package_sign.BAD_SIGNATURE)
        self.assertEqual(result["status"], "bad")

    def test_an_unknown_signature_word_is_refused(self):
        self.assertEqual(package_sign.verify(ENTRY, evidence(signature="maybe"))["reason"],
                         package_sign.BAD_SIGNATURE)

    def test_a_signature_word_is_case_insensitive(self):
        self.assertTrue(package_sign.verify(ENTRY, evidence(signature="GOOD"))["ok"])


class KeyTests(unittest.TestCase):
    def test_a_missing_key_is_refused(self):
        self.assertEqual(package_sign.verify(ENTRY, evidence(key=None))["reason"], package_sign.NO_KEY)

    def test_a_short_key_id_is_refused(self):
        self.assertEqual(package_sign.verify(ENTRY, evidence(key=KEY[-8:]))["reason"], package_sign.SHORT_KEY)

    def test_a_key_outside_the_trusted_list_is_refused(self):
        result = package_sign.verify(ENTRY, evidence(key=OTHER))
        self.assertEqual(result["reason"], package_sign.UNKNOWN_KEY)
        self.assertEqual(result["status"], "untrusted")

    def test_no_trusted_keys_is_refused(self):
        self.assertEqual(package_sign.verify(ENTRY, evidence(pinned=[]))["reason"], package_sign.NO_PINNED)

    def test_a_short_pinned_key_is_refused(self):
        self.assertEqual(package_sign.verify(ENTRY, evidence(pinned=["ABCD1234"]))["reason"],
                         package_sign.SHORT_KEY)

    def test_one_trusted_key_among_many_is_enough(self):
        self.assertTrue(package_sign.verify(ENTRY, evidence(pinned=[OTHER, KEY]))["ok"])

    def test_a_lowercase_key_matches_an_uppercase_pin(self):
        self.assertTrue(package_sign.verify(ENTRY, evidence(key=KEY.lower()))["ok"])


class AcceptedTests(unittest.TestCase):
    def test_a_fully_checked_package_is_accepted(self):
        result = package_sign.verify(ENTRY, GOOD)
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["sha256"], DIGEST)

    def test_the_digest_check_comes_after_the_signature(self):
        result = package_sign.verify(ENTRY, evidence(actual_sha256="cd" * 32, key=OTHER))
        self.assertEqual(result["reason"], package_sign.UNKNOWN_KEY)


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.good = package_sign.verify(ENTRY, GOOD)
        self.bad = package_sign.verify(ENTRY, evidence(signature="missing"))

    def test_all_accepted_packages_pass(self):
        result = package_sign.summary([self.good])
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["accepted"]), 1)

    def test_one_refused_package_refuses_the_set(self):
        result = package_sign.summary([self.good, self.bad])
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], package_sign.NO_SIGNATURE)
        self.assertEqual(len(result["refused"]), 1)

    def test_an_empty_set_is_accepted(self):
        self.assertTrue(package_sign.summary([])["ok"])

    def test_a_summary_needs_a_list(self):
        self.assertFalse(package_sign.summary("vim")["ok"])

    def test_a_summary_refuses_a_bare_value(self):
        with self.assertRaises(ValueError):
            package_sign.summary(["vim"])


class LineTests(unittest.TestCase):
    def test_a_verified_package_is_one_line(self):
        text = package_sign.line(package_sign.verify(ENTRY, GOOD))
        self.assertIn("vim", text)
        self.assertNotIn("\n", text)

    def test_a_refused_package_is_one_line(self):
        text = package_sign.line(package_sign.verify(ENTRY, evidence(signature="bad")))
        self.assertIn(package_sign.BAD_SIGNATURE, text)
        self.assertNotIn("\n", text)

    def test_a_clean_summary_counts_the_packages(self):
        result = package_sign.summary([package_sign.verify(ENTRY, GOOD)])
        self.assertIn("1", package_sign.line(result))

    def test_a_mixed_summary_counts_both_sides(self):
        result = package_sign.summary([
            package_sign.verify(ENTRY, GOOD),
            package_sign.verify(ENTRY, evidence(signature="missing")),
        ])
        text = package_sign.line(result)
        self.assertIn("1", text)
        self.assertNotIn("\n", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            package_sign.line({"name": "vim"})


if __name__ == "__main__":
    unittest.main()
