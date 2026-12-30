"""A signed list of what an update brings, and whether it is really signed for it."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import update_manifest as manifest


PIN = "b" * 40
GOOD_ORIGIN = "https://github.com/clawahmed-web/Abo-Rawya-OS/releases/download/v1.4/update.json"
FILES = [{"path": "usr/bin/x", "sha256": "a" * 64, "bytes": 100}]


def doc(**kwargs):
    base = {"version": "1.4", "channel": "stable", "files": [dict(FILES[0])]}
    base.update(kwargs)
    return base


def signed(**kwargs):
    body = doc(**kwargs)
    return body, {"fingerprint": PIN, "state": "good", "over": manifest.digest(body)}


def verify(body=None, origin=GOOD_ORIGIN, signature=None, trusted=(PIN,), actual=None):
    if body is None:
        body = doc()
    if signature is None:
        signature = {"fingerprint": PIN, "state": "good", "over": manifest.digest(body)}
    return manifest.verify(body, origin, signature, list(trusted), actual=actual)


class CanonicalTests(unittest.TestCase):
    def test_the_same_manifest_gives_the_same_text(self):
        self.assertEqual(manifest.canonical(doc()), manifest.canonical(doc()))

    def test_key_order_does_not_change_the_text(self):
        one = {"version": "1.4", "channel": "stable", "files": [dict(FILES[0])]}
        two = {"channel": "stable", "files": [dict(FILES[0])], "version": "1.4"}
        self.assertEqual(manifest.canonical(one), manifest.canonical(two))

    def test_the_text_has_no_spaces(self):
        self.assertNotIn(": ", manifest.canonical(doc()))

    def test_the_text_has_no_newlines(self):
        self.assertNotIn("\n", manifest.canonical(doc()))

    def test_a_manifest_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            manifest.canonical("update")

    def test_the_digest_is_sha256(self):
        self.assertEqual(len(manifest.digest(doc())), 64)

    def test_two_different_versions_give_two_digests(self):
        self.assertNotEqual(manifest.digest(doc()), manifest.digest(doc(version="1.5")))

    def test_a_changed_digest_changes_the_manifest_digest(self):
        other = [{"path": "usr/bin/x", "sha256": "c" * 64, "bytes": 100}]
        self.assertNotEqual(manifest.digest(doc()), manifest.digest(doc(files=other)))


class OriginTests(unittest.TestCase):
    def test_a_github_release_is_accepted(self):
        self.assertEqual(verify()["state"], manifest.OK)

    def test_a_release_asset_host_is_accepted(self):
        self.assertEqual(verify(origin="https://release-assets.githubusercontent.com/x")["state"],
                         manifest.OK)

    def test_a_plain_http_origin_is_refused(self):
        with self.assertRaises(ValueError):
            verify(origin="http://github.com/x")

    def test_another_site_is_refused(self):
        with self.assertRaises(ValueError):
            verify(origin="https://files.example.com/x")

    def test_a_host_that_copies_github_is_refused(self):
        with self.assertRaises(ValueError):
            verify(origin="https://github.com.evil.example/x")

    def test_an_origin_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            verify(origin=5)


class VersionTests(unittest.TestCase):
    def test_a_plain_version_is_accepted(self):
        self.assertEqual(verify()["version"], "1.4")

    def test_a_version_that_is_not_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(version="v1.4"))

    def test_a_missing_version_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body={"channel": "stable", "files": [dict(FILES[0])]})


class ChannelTests(unittest.TestCase):
    def test_stable_is_accepted(self):
        self.assertEqual(verify()["channel"], "stable")

    def test_beta_is_accepted(self):
        self.assertEqual(verify(body=doc(channel="beta"))["state"], manifest.OK)

    def test_experimental_is_accepted(self):
        self.assertEqual(verify(body=doc(channel="experimental"))["state"], manifest.OK)

    def test_a_made_up_channel_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(channel="nightly"))


class FileTests(unittest.TestCase):
    def test_an_empty_file_list_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(files=[]))

    def test_a_file_without_a_path_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(files=[{"sha256": "a" * 64, "bytes": 1}]))

    def test_a_file_without_a_digest_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(files=[{"path": "x", "bytes": 1}]))

    def test_a_file_without_a_size_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(files=[{"path": "x", "sha256": "a" * 64}]))

    def test_a_file_of_zero_bytes_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(files=[{"path": "x", "sha256": "a" * 64, "bytes": 0}]))

    def test_a_short_digest_is_refused(self):
        with self.assertRaises(ValueError):
            verify(body=doc(files=[{"path": "x", "sha256": "abc", "bytes": 1}]))

    def test_the_checksum_lines_carry_the_digest_and_the_path(self):
        line = manifest.checksum_lines(doc())[0]
        self.assertTrue(line.startswith("a" * 64))
        self.assertTrue(line.endswith("usr/bin/x"))

    def test_the_checksum_lines_cover_every_file(self):
        two = [dict(FILES[0]), {"path": "usr/bin/y", "sha256": "c" * 64, "bytes": 2}]
        self.assertEqual(len(manifest.checksum_lines(doc(files=two))), 2)


class SignatureTests(unittest.TestCase):
    def test_a_good_signature_from_a_trusted_key_is_accepted(self):
        self.assertTrue(verify()["ok"])

    def test_a_missing_signature_is_refused(self):
        with self.assertRaises(ValueError):
            verify(signature="signed")

    def test_a_signature_without_a_fingerprint_is_refused(self):
        with self.assertRaises(ValueError):
            verify(signature={"state": "good", "over": manifest.digest(doc())})

    def test_a_short_key_id_is_refused(self):
        with self.assertRaises(ValueError):
            verify(signature={"fingerprint": "ABCD1234", "state": "good",
                              "over": manifest.digest(doc())})

    def test_a_key_that_is_not_trusted_is_refused(self):
        body = doc()
        answer = verify(body=body, signature={"fingerprint": "c" * 40, "state": "good",
                                              "over": manifest.digest(body)}, trusted=(PIN,))
        self.assertEqual(answer["reason"], manifest.UNKNOWN_KEY)

    def test_a_bad_signature_is_refused(self):
        body = doc()
        answer = verify(body=body, signature={"fingerprint": PIN, "state": "bad",
                                              "over": manifest.digest(body)})
        self.assertEqual(answer["reason"], manifest.BAD_STATE)

    def test_a_signature_over_another_manifest_is_refused(self):
        body = doc()
        answer = verify(body=body, signature={"fingerprint": PIN, "state": "good",
                                              "over": "d" * 64})
        self.assertEqual(answer["reason"], manifest.NOT_THIS_MANIFEST)

    def test_an_empty_trusted_list_is_refused(self):
        with self.assertRaises(ValueError):
            verify(trusted=())

    def test_a_fingerprint_with_spaces_is_read(self):
        spaced = " ".join(PIN[index:index + 4] for index in range(0, 40, 4)).upper()
        body = doc()
        answer = verify(body=body, signature={"fingerprint": spaced, "state": "good",
                                              "over": manifest.digest(body)})
        self.assertEqual(answer["state"], manifest.OK)

    def test_the_answer_names_the_signer(self):
        self.assertEqual(verify()["signer"], PIN)


class ActualTests(unittest.TestCase):
    def test_matching_digests_pass(self):
        self.assertTrue(verify(actual={"usr/bin/x": "a" * 64})["ok"])

    def test_a_different_digest_is_refused(self):
        self.assertFalse(verify(actual={"usr/bin/x": "c" * 64})["ok"])

    def test_a_missing_file_is_refused(self):
        self.assertFalse(verify(actual={})["ok"])

    def test_the_refusal_names_the_file(self):
        self.assertIn("usr/bin/x", verify(actual={"usr/bin/x": "c" * 64})["reason"])

    def test_a_reading_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            verify(actual=["usr/bin/x"])

    def test_capitals_in_the_computed_digest_are_read(self):
        self.assertTrue(verify(actual={"usr/bin/x": "A" * 64})["ok"])


class ShapeTests(unittest.TestCase):
    def test_a_good_answer_carries_the_file_count(self):
        self.assertEqual(verify()["files"], 1)

    def test_a_good_answer_carries_the_digest(self):
        self.assertEqual(verify()["digest"], manifest.digest(doc()))

    def test_a_good_answer_carries_the_origin(self):
        self.assertEqual(verify()["origin"], GOOD_ORIGIN)

    def test_describe_reads_the_reason(self):
        self.assertIn("متحقق", manifest.describe(verify()))

    def test_describe_refuses_an_unknown_answer(self):
        with self.assertRaises(ValueError):
            manifest.describe({"state": "maybe"})

    def test_the_module_does_not_go_to_the_network(self):
        source = (LIB / "update_manifest.py").read_text(encoding="utf-8")
        for word in ("import socket", "import urllib", "import requests", "urlopen", "subprocess"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
