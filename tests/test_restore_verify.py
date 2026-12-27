"""After an interrupted restore the owner gets a plain per-file answer.

The positive case is a finished restore. The rest are the interruptions that
matter: nothing written yet, half written, written wrong, a file replaced by a
symlink, and a snapshot that does not verify at all.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from restore_verify import describe_restore_verification, verify_restored


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Fixture(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.base = Path(self._dir.name)
        self.snapshot = self.base / "snapshot"
        self.snapshot.mkdir()
        self.target = self.base / "target"

    def snapshot_files(self, files):
        entries = []
        for name, data in files.items():
            path = self.snapshot / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            entries.append({"path": name, "sha256": sha(data), "size": len(data)})
        (self.snapshot / "files.json").write_text(json.dumps(entries), encoding="utf-8")

    def restored_files(self, files):
        self.target.mkdir(exist_ok=True)
        for name, data in files.items():
            path = self.target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


class VerifyTests(Fixture):
    def test_a_finished_restore_is_complete(self):
        self.snapshot_files({"notes.txt": b"hello", "cfg/a.ini": b"[x]\n"})
        self.restored_files({"notes.txt": b"hello", "cfg/a.ini": b"[x]\n"})
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(result["counts"], {"complete": 2, "missing": 0, "mismatched": 0})
        self.assertEqual(result["pending"], [])
        self.assertIn("all 2 file(s) match", describe_restore_verification(result))

    def test_an_untouched_target_reports_everything_missing(self):
        self.snapshot_files({"notes.txt": b"hello"})
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["state"], "empty")
        self.assertEqual(result["counts"]["missing"], 1)
        self.assertEqual(result["pending"], ["notes.txt"])
        self.assertIn("Nothing has been restored", describe_restore_verification(result))

    def test_an_interrupted_restore_is_partial_and_lists_the_pending_files(self):
        self.snapshot_files({"a.txt": b"a", "b.txt": b"b", "c.txt": b"c"})
        self.restored_files({"a.txt": b"a"})
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["state"], "partial")
        self.assertEqual(result["counts"]["complete"], 1)
        self.assertEqual(result["counts"]["missing"], 2)
        self.assertEqual(result["pending"], ["b.txt", "c.txt"])
        self.assertIn("incomplete", describe_restore_verification(result))

    def test_a_wrong_file_is_mismatched_not_complete(self):
        self.snapshot_files({"a.txt": b"a"})
        self.restored_files({"a.txt": b"tampered"})
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["counts"]["mismatched"], 1)
        self.assertEqual(result["files"][0]["actual_sha256"], sha(b"tampered"))
        self.assertEqual(result["files"][0]["expected_sha256"], sha(b"a"))

    def test_a_symlinked_file_is_mismatched_and_never_followed(self):
        self.snapshot_files({"a.txt": b"a"})
        self.target.mkdir()
        outside = self.base / "outside.txt"
        outside.write_bytes(b"a")
        (self.target / "a.txt").symlink_to(outside)
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["counts"]["mismatched"], 1)
        self.assertIsNone(result["files"][0]["actual_sha256"])

    def test_extra_files_in_the_target_are_not_reported_as_problems(self):
        self.snapshot_files({"a.txt": b"a"})
        self.restored_files({"a.txt": b"a", "mine.txt": b"mine"})
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["state"], "complete")
        self.assertEqual(len(result["files"]), 1)

    def test_an_unverifiable_snapshot_is_blocked(self):
        (self.snapshot / "files.json").write_text("not json", encoding="utf-8")
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["state"], "blocked")
        self.assertTrue(result["reason"])
        self.assertIn("cannot be checked", describe_restore_verification(result))

    def test_a_symlinked_target_root_is_refused(self):
        self.snapshot_files({"a.txt": b"a"})
        real = self.base / "real"
        real.mkdir()
        self.target.symlink_to(real)
        result = verify_restored(self.snapshot, self.target)
        self.assertEqual(result["state"], "blocked")
        self.assertIn("plain directory", result["reason"])

    def test_a_relative_target_is_refused(self):
        self.snapshot_files({"a.txt": b"a"})
        with self.assertRaises(ValueError):
            verify_restored(self.snapshot, "relative/path")

    def test_describe_refuses_a_foreign_result(self):
        with self.assertRaises(ValueError):
            describe_restore_verification({"state": "complete"})
        with self.assertRaises(ValueError):
            describe_restore_verification({"state": "maybe", "counts": {"complete": 0}})


if __name__ == "__main__":
    unittest.main()
