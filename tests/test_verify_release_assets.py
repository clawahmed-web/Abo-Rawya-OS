"""A release link counts only when the bytes behind it are the published ones.

The negative cases are the point: a 404, a short download, a wrong hash and a
malformed expectation all have to fail loudly instead of reporting a good release.
"""
import hashlib
import io
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_release_assets as verify  # noqa: E402


def sha(data):
    return hashlib.sha256(data).hexdigest()


class FakeResponse(io.BytesIO):
    def __init__(self, payload, status=200):
        super().__init__(payload)
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def opener_for(payload, status=200):
    calls = []

    def opener(url, timeout=None):
        calls.append(url)
        return FakeResponse(payload, status=status)

    opener.calls = calls
    return opener


class UrlTests(unittest.TestCase):
    def test_the_public_download_url_is_built_the_way_a_visitor_clicks_it(self):
        self.assertEqual(verify.asset_url("me/repo", "v1.2-iso-2026-12-27", "part-0"),
                         "https://github.com/me/repo/releases/download/v1.2-iso-2026-12-27/part-0")

    def test_a_bad_repo_or_name_is_refused(self):
        for repo, tag, name in (("norepo", "v1", "a"), ("a/b/c", "v1", "a"), ("a/b", "", "a"),
                                ("a/b", "v1", ""), ("a/b", "v1", "x/y")):
            with self.assertRaises(ValueError):
                verify.asset_url(repo, tag, name)


class ExpectationTests(unittest.TestCase):
    def test_a_size_and_hash_are_parsed(self):
        name, size, digest = verify.parse_expectation("part-0=1900000000:" + "a" * 64)
        self.assertEqual((name, size), ("part-0", 1900000000))
        self.assertEqual(digest, "a" * 64)

    def test_a_size_alone_is_allowed(self):
        self.assertEqual(verify.parse_expectation("part-1=12"), ("part-1", 12, None))

    def test_malformed_expectations_are_refused(self):
        for text in ("part-0", "part-0=abc", "part-0=1:2:3", "part-0=1:nothex",
                     "part-0=-1", "part-0=" + str(9 * 1024 ** 4)):
            with self.assertRaises(ValueError):
                verify.parse_expectation(text)


class CheckTests(unittest.TestCase):
    def test_a_matching_asset_passes(self):
        payload = b"iso-bytes"
        result = verify.check_asset("https://example.invalid/a", len(payload), sha(payload),
                                    opener=opener_for(payload))
        self.assertTrue(result["ok"])
        self.assertEqual(result["bytes"], len(payload))
        self.assertEqual(result["sha256"], sha(payload))

    def test_a_wrong_size_fails(self):
        payload = b"short"
        result = verify.check_asset("https://example.invalid/a", len(payload) + 1, None,
                                    opener=opener_for(payload))
        self.assertFalse(result["ok"])
        self.assertIn("expected", result["reason"])

    def test_a_wrong_hash_fails(self):
        payload = b"tampered"
        result = verify.check_asset("https://example.invalid/a", len(payload), "0" * 64,
                                    opener=opener_for(payload))
        self.assertFalse(result["ok"])
        self.assertIn("SHA-256", result["reason"])

    def test_a_404_is_reported_not_raised(self):
        def opener(url, timeout=None):
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

        result = verify.check_asset("https://example.invalid/a", 1, None, opener=opener)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], 404)

    def test_a_network_error_is_reported_not_raised(self):
        def opener(url, timeout=None):
            raise urllib.error.URLError("no route")

        result = verify.check_asset("https://example.invalid/a", 1, None, opener=opener)
        self.assertFalse(result["ok"])
        self.assertIn("URLError", result["reason"])

    def test_a_non_200_status_fails(self):
        result = verify.check_asset("https://example.invalid/a", 3, None,
                                    opener=opener_for(b"abc", status=206))
        self.assertFalse(result["ok"])
        self.assertIn("200", result["reason"])


class ReportTests(unittest.TestCase):
    def test_all_assets_must_pass(self):
        payload = b"part"
        report = verify.verify("me/repo", "v1", ["a=4:" + sha(payload)], opener=opener_for(payload))
        self.assertTrue(report["ok"])
        self.assertEqual(report["assets"][0]["url"],
                         "https://github.com/me/repo/releases/download/v1/a")

    def test_one_bad_asset_fails_the_whole_report(self):
        payload = b"part"
        report = verify.verify("me/repo", "v1", ["a=4", "b=999"], opener=opener_for(payload))
        self.assertFalse(report["ok"])
        self.assertEqual([item["ok"] for item in report["assets"]], [True, False])

    def test_an_empty_expectation_list_is_refused(self):
        with self.assertRaises(ValueError):
            verify.verify("me/repo", "v1", [])


if __name__ == "__main__":
    unittest.main()
