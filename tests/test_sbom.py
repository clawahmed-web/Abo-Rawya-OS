"""A bill of materials nobody can verify is a claim, not a record."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import sbom


def pkg(name="bash", version="5.2", source="apt", license="GPL-3.0"):
    row = {"name": name, "version": version, "source": source}
    if license is not None:
        row["license"] = license
    return row


class BuildTests(unittest.TestCase):
    def test_a_list_of_packages_builds(self):
        self.assertTrue(sbom.build([pkg()])["ok"])

    def test_the_count_is_the_number_of_packages(self):
        self.assertEqual(sbom.build([pkg(), pkg(name="zsh")])["count"], 2)

    def test_an_empty_list_is_refused(self):
        self.assertFalse(sbom.build([])["ok"])

    def test_an_empty_list_says_why(self):
        self.assertEqual(sbom.build([])["reason"], sbom.EMPTY)

    def test_something_that_is_not_a_list_is_refused(self):
        self.assertEqual(sbom.build("bash")["reason"], sbom.NOT_A_LIST)

    def test_an_entry_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            sbom.build([{"version": "1", "source": "apt"}])

    def test_an_entry_without_a_version_is_refused(self):
        with self.assertRaises(ValueError):
            sbom.build([{"name": "bash", "source": "apt"}])

    def test_an_entry_without_a_source_is_refused(self):
        with self.assertRaises(ValueError):
            sbom.build([{"name": "bash", "version": "1"}])

    def test_an_entry_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            sbom.build(["bash"])

    def test_a_missing_licence_is_recorded_not_invented(self):
        doc = sbom.build([pkg(license=None)])
        self.assertEqual(doc["packages"][0]["license"], sbom.NOASSERTION)

    def test_the_order_is_stable_whatever_the_input_order(self):
        one = sbom.build([pkg(name="zsh"), pkg(name="bash")])
        two = sbom.build([pkg(name="bash"), pkg(name="zsh")])
        self.assertEqual(one["packages"], two["packages"])

    def test_the_same_package_twice_is_one_entry(self):
        doc = sbom.build([pkg(), pkg()])
        self.assertEqual(doc["count"], 2)

    def test_the_same_package_with_two_descriptions_is_refused(self):
        doc = sbom.build([pkg(license="MIT"), pkg(license="GPL-3.0")])
        self.assertFalse(doc["ok"])

    def test_the_conflict_says_why(self):
        doc = sbom.build([pkg(license="MIT"), pkg(license="GPL-3.0")])
        self.assertEqual(doc["reason"], sbom.CONFLICT)

    def test_the_project_name_is_kept(self):
        self.assertEqual(sbom.build([pkg()], "Abo Rawya OS")["project"], "Abo Rawya OS")


class DigestTests(unittest.TestCase):
    def test_a_document_carries_a_digest(self):
        self.assertTrue(sbom.build([pkg()])["digest"])

    def test_the_same_packages_give_the_same_digest(self):
        one = sbom.build([pkg(), pkg(name="zsh")])
        two = sbom.build([pkg(name="zsh"), pkg()])
        self.assertEqual(one["digest"], two["digest"])

    def test_a_changed_version_changes_the_digest(self):
        one = sbom.build([pkg(version="5.2")])
        two = sbom.build([pkg(version="5.3")])
        self.assertNotEqual(one["digest"], two["digest"])

    def test_a_matching_digest_verifies(self):
        doc = sbom.build([pkg()])
        self.assertTrue(sbom.verify(doc)["ok"])

    def test_an_edited_list_fails_verification(self):
        doc = sbom.build([pkg()])
        doc["packages"].append({"name": "extra", "version": "1", "source": "apt",
                                "license": "MIT"})
        self.assertFalse(sbom.verify(doc)["ok"])

    def test_a_wrong_digest_says_why(self):
        doc = sbom.build([pkg()])
        self.assertEqual(sbom.verify(doc, "0" * 64)["reason"], sbom.DIGEST_MISMATCH)

    def test_a_document_without_a_digest_does_not_verify(self):
        doc = sbom.build([pkg()])
        doc.pop("digest")
        self.assertFalse(sbom.verify(doc)["ok"])

    def test_a_digest_needs_a_document(self):
        with self.assertRaises(ValueError):
            sbom.digest({"count": 0})


class GapTests(unittest.TestCase):
    def test_an_unknown_licence_is_a_gap(self):
        doc = sbom.build([pkg(license=None)])
        self.assertEqual(sbom.gaps(doc), ["bash"])

    def test_a_known_licence_is_not_a_gap(self):
        self.assertEqual(sbom.gaps(sbom.build([pkg()])), [])

    def test_gaps_need_a_document(self):
        with self.assertRaises(ValueError):
            sbom.gaps([])


class LineTests(unittest.TestCase):
    def test_the_line_counts_the_packages(self):
        self.assertIn("2 حزمة", sbom.line(sbom.build([pkg(), pkg(name="zsh")])))

    def test_the_line_counts_the_gaps(self):
        self.assertIn("1 من غير ترخيص", sbom.line(sbom.build([pkg(license=None)])))

    def test_a_refusal_has_a_line(self):
        self.assertIn(sbom.EMPTY, sbom.line(sbom.build([])))

    def test_a_line_needs_a_document(self):
        with self.assertRaises(ValueError):
            sbom.line({"packages": []})


if __name__ == "__main__":
    unittest.main()
