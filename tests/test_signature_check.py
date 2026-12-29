"""A good signature from the wrong key, or over the wrong bytes, is not a pass."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import signature_check

GOOD = "a" * 64


def report(status="good", fingerprint=None, digest=GOOD):
    return {"status": status,
            "fingerprint": fingerprint if fingerprint is not None
            else signature_check.KEY_FINGERPRINT,
            "digest": digest}


class NormaliseTests(unittest.TestCase):
    def test_spaces_go_away(self):
        self.assertEqual(signature_check.normalise("CC49 EB9E"), "CC49EB9E")

    def test_colons_go_away(self):
        self.assertEqual(signature_check.normalise("CC:49:EB"), "CC49EB")

    def test_lower_case_becomes_upper(self):
        self.assertEqual(signature_check.normalise("cc49eb"), "CC49EB")

    def test_a_fingerprint_is_text(self):
        with self.assertRaises(ValueError):
            signature_check.normalise(4096)


class CheckTests(unittest.TestCase):
    def test_a_good_signature_from_our_key_passes(self):
        self.assertTrue(signature_check.check(report())["ok"])

    def test_the_verdict_says_why(self):
        self.assertEqual(signature_check.check(report())["reason"], signature_check.READY)

    def test_a_bad_signature_is_refused(self):
        self.assertFalse(signature_check.check(report(status="bad"))["ok"])

    def test_a_bad_signature_says_so(self):
        self.assertEqual(signature_check.check(report(status="bad"))["reason"],
                         signature_check.BAD_SIGNATURE)

    def test_an_expired_key_is_refused(self):
        self.assertEqual(signature_check.check(report(status="expired"))["reason"],
                         signature_check.EXPIRED_KEY)

    def test_an_unknown_key_is_refused(self):
        self.assertEqual(signature_check.check(report(status="no public key"))["reason"],
                         signature_check.UNKNOWN_KEY)

    def test_another_key_is_refused_even_when_the_signature_is_good(self):
        self.assertEqual(signature_check.check(report(fingerprint="AB" * 20))["reason"],
                         signature_check.WRONG_KEY)

    def test_the_primary_key_is_not_the_signing_key(self):
        primary = "CAF6DAD905C306990FDD82440F80176BEFA49236"
        self.assertEqual(signature_check.check(report(fingerprint=primary))["reason"],
                         signature_check.WRONG_KEY)

    def test_a_short_key_id_is_refused(self):
        self.assertEqual(signature_check.check(report(fingerprint="19B3C7BC"))["reason"],
                         signature_check.SHORT_KEY)

    def test_a_short_expectation_is_refused(self):
        self.assertEqual(signature_check.check(report(), expected="19B3C7BC")["reason"],
                         signature_check.SHORT_KEY)

    def test_a_digest_that_is_not_sha256_is_refused(self):
        self.assertEqual(signature_check.check(report(digest="abc"))["reason"],
                         signature_check.BAD_DIGEST)

    def test_a_digest_with_odd_characters_is_refused(self):
        self.assertEqual(signature_check.check(report(digest="z" * 64))["reason"],
                         signature_check.BAD_DIGEST)

    def test_the_digest_comes_back_lower_case(self):
        verdict = signature_check.check(report(digest="A" * 64))
        self.assertEqual(verdict["digest"], "a" * 64)

    def test_the_fingerprint_comes_back_normalised(self):
        spaced = "CC49 EB9E 13EE D97A 6B69  AB0D 8FBD 3430 19B3 C7BC"
        self.assertEqual(signature_check.check(report(fingerprint=spaced))["fingerprint"],
                         signature_check.KEY_FINGERPRINT)

    def test_a_report_needs_a_status(self):
        with self.assertRaises(ValueError):
            signature_check.check({"fingerprint": signature_check.KEY_FINGERPRINT})

    def test_a_report_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            signature_check.check(["good"])


class BindTests(unittest.TestCase):
    def document(self):
        import sbom
        return sbom.build([{"name": "bash", "version": "5.2", "source": "apt",
                            "license": "GPL-3.0"}])

    def test_a_signature_over_this_document_binds(self):
        doc = self.document()
        self.assertTrue(signature_check.binds(doc, report(digest=doc["digest"]))["ok"])

    def test_a_signature_over_another_file_does_not_bind(self):
        doc = self.document()
        verdict = signature_check.binds(doc, report(digest="b" * 64))
        self.assertEqual(verdict["reason"], signature_check.WRONG_BYTES)

    def test_a_bad_signature_never_binds(self):
        doc = self.document()
        self.assertFalse(signature_check.binds(doc, report(status="bad", digest=doc["digest"]))["ok"])

    def test_a_document_without_a_package_list_is_refused(self):
        with self.assertRaises(ValueError):
            signature_check.binds({"count": 0}, report())


class LineTests(unittest.TestCase):
    def test_an_accepted_signature_has_a_line(self):
        self.assertIn("مقبول", signature_check.line(signature_check.check(report())))

    def test_a_refusal_has_a_line(self):
        self.assertIn(signature_check.WRONG_KEY,
                      signature_check.line(signature_check.check(report(fingerprint="AB" * 20))))

    def test_a_line_needs_a_verdict(self):
        with self.assertRaises(ValueError):
            signature_check.line({"reason": "x"})


if __name__ == "__main__":
    unittest.main()
