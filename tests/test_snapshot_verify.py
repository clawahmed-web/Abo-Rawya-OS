"""A snapshot is valid only when its contents and its manifest both check out."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import snapshot_verify

HASH = "a" * 64
OTHER = "b" * 64


def entry(size=1, sha=HASH):
    return {"size": size, "sha256": sha}


def snapshot(files=None, name="nightly", created="2026-12-29T04:00:00Z"):
    return snapshot_verify.record(name, created, files if files is not None else {"a.txt": entry()})


class RecordTests(unittest.TestCase):
    def test_a_record_carries_a_manifest(self):
        self.assertEqual(len(snapshot()["manifest"]), 64)

    def test_a_record_keeps_its_entries(self):
        self.assertIn("a.txt", snapshot()["entries"])

    def test_a_record_needs_a_name(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("  ", "2026-12-29T04:00:00Z", {"a.txt": entry()})

    def test_a_record_needs_a_timestamp(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("nightly", "last night", {"a.txt": entry()})

    def test_a_timestamp_with_an_offset_is_accepted(self):
        body = snapshot_verify.record("nightly", "2026-12-29T04:00:00+02:00", {"a.txt": entry()})
        self.assertTrue(body["created"].endswith("+02:00"))

    def test_an_empty_snapshot_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("nightly", "2026-12-29T04:00:00Z", {})

    def test_an_entry_without_a_sha256_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("nightly", "2026-12-29T04:00:00Z", {"a.txt": {"size": 1}})

    def test_a_short_hash_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("nightly", "2026-12-29T04:00:00Z", {"a.txt": entry(sha="abc")})

    def test_an_absolute_path_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("nightly", "2026-12-29T04:00:00Z", {"/etc/passwd": entry()})

    def test_a_path_that_steps_up_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_verify.record("nightly", "2026-12-29T04:00:00Z", {"../a.txt": entry()})

    def test_an_upper_case_hash_is_stored_lower_case(self):
        body = snapshot_verify.record("nightly", "2026-12-29T04:00:00Z", {"a.txt": entry(sha="A" * 64)})
        self.assertEqual(body["entries"]["a.txt"]["sha256"], "a" * 64)


class ManifestTests(unittest.TestCase):
    def test_the_same_contents_give_the_same_manifest(self):
        self.assertEqual(snapshot()["manifest"], snapshot()["manifest"])

    def test_a_different_name_changes_the_manifest(self):
        self.assertNotEqual(snapshot()["manifest"], snapshot(name="weekly")["manifest"])

    def test_a_different_timestamp_changes_the_manifest(self):
        self.assertNotEqual(
            snapshot()["manifest"], snapshot(created="2026-12-30T04:00:00Z")["manifest"]
        )

    def test_a_different_size_changes_the_manifest(self):
        self.assertNotEqual(
            snapshot()["manifest"],
            snapshot({"a.txt": entry(size=9)})["manifest"],
        )

    def test_a_different_hash_changes_the_manifest(self):
        self.assertNotEqual(
            snapshot()["manifest"],
            snapshot({"a.txt": entry(sha=OTHER)})["manifest"],
        )

    def test_an_edited_entry_no_longer_matches_the_manifest(self):
        body = snapshot()
        body["entries"]["a.txt"]["size"] = 99
        report = snapshot_verify.verify(body, {"a.txt": entry(size=99)})
        self.assertFalse(report["manifest_ok"])
        self.assertFalse(report["ok"])


class VerifyTests(unittest.TestCase):
    def test_a_matching_snapshot_is_valid(self):
        report = snapshot_verify.verify(snapshot(), {"a.txt": entry()})
        self.assertTrue(report["ok"])

    def test_a_missing_file_is_reported(self):
        report = snapshot_verify.verify(snapshot(), {})
        self.assertEqual(report["missing"], ["a.txt"])
        self.assertFalse(report["ok"])

    def test_an_extra_file_is_reported(self):
        report = snapshot_verify.verify(snapshot(), {"a.txt": entry(), "b.txt": entry()})
        self.assertEqual(report["extra"], ["b.txt"])
        self.assertFalse(report["ok"])

    def test_a_changed_size_is_reported(self):
        report = snapshot_verify.verify(snapshot(), {"a.txt": entry(size=2)})
        self.assertEqual(report["changed"], ["a.txt"])

    def test_a_changed_hash_is_reported(self):
        report = snapshot_verify.verify(snapshot(), {"a.txt": entry(sha=OTHER)})
        self.assertEqual(report["changed"], ["a.txt"])

    def test_a_same_size_with_a_new_hash_is_still_changed(self):
        report = snapshot_verify.verify(snapshot(), {"a.txt": entry(size=1, sha=OTHER)})
        self.assertFalse(report["ok"])

    def test_the_report_says_how_many_were_checked(self):
        report = snapshot_verify.verify(snapshot(), {"a.txt": entry()})
        self.assertEqual(report["checked"], 1)

    def test_a_snapshot_without_a_manifest_is_refused(self):
        body = snapshot()
        del body["manifest"]
        with self.assertRaises(ValueError):
            snapshot_verify.verify(body, {"a.txt": entry()})

    def test_something_that_is_not_a_snapshot_is_refused(self):
        with self.assertRaises(ValueError):
            snapshot_verify.verify(["a.txt"], {})

    def test_a_snapshot_is_never_repaired(self):
        body = snapshot()
        actual = {"a.txt": entry(size=5)}
        snapshot_verify.verify(body, actual)
        self.assertEqual(body["entries"]["a.txt"]["size"], 1)
        self.assertEqual(actual["a.txt"]["size"], 5)


if __name__ == "__main__":
    unittest.main()
