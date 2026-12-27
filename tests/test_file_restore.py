"""A restore writes only after a verified plan and an explicit confirmation.

The positive cases cover a clean plan and a clean apply. The negative cases are
the point: a changed source, a tampered manifest, a path that escapes the root, a
symlink, a wrong confirmation and an unverified plan all have to stop the restore
instead of writing something plausible.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from file_restore import (RestoreError, apply_restore, describe_restore, plan_restore,
                          read_manifest)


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

    def write(self, name, data):
        path = self.snapshot / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {"path": name, "sha256": sha(data), "size": len(data)}

    def manifest(self, entries):
        (self.snapshot / "files.json").write_text(json.dumps(entries), encoding="utf-8")


class PlanTests(Fixture):
    def test_a_clean_snapshot_plans_without_writing_anything(self):
        entries = [self.write("notes.txt", b"hello"), self.write("cfg/app.ini", b"[a]\n1\n")]
        self.manifest(entries)
        plan = plan_restore(self.snapshot, self.target)
        self.assertEqual(plan["state"], "ok")
        self.assertFalse(plan["executes"])
        self.assertEqual(len(plan["files"]), 2)
        self.assertEqual(len(plan["plan_digest"]), 64)
        self.assertFalse(self.target.exists(), "planning must not create the target")
        self.assertIn("nothing has been written", describe_restore(plan))

    def test_a_changed_source_blocks_the_plan(self):
        entry = self.write("notes.txt", b"hello")
        self.manifest([entry])
        (self.snapshot / "notes.txt").write_bytes(b"tampered")
        plan = plan_restore(self.snapshot, self.target)
        self.assertEqual(plan["state"], "blocked")
        self.assertIn("does not match the hash", " ".join(plan["reasons"]))
        self.assertIn("blocked", describe_restore(plan))

    def test_a_size_mismatch_blocks_the_plan(self):
        entry = self.write("notes.txt", b"hello")
        entry["size"] = 99
        self.manifest([entry])
        plan = plan_restore(self.snapshot, self.target)
        self.assertEqual(plan["state"], "blocked")
        self.assertIn("different size", " ".join(plan["reasons"]))

    def test_unsafe_manifest_entries_are_refused(self):
        cases = [
            [{"path": "../escape.txt", "sha256": sha(b"x"), "size": 1}],
            [{"path": "/etc/passwd", "sha256": sha(b"x"), "size": 1}],
            [{"path": "a/../../b", "sha256": sha(b"x"), "size": 1}],
            [{"path": "ok.txt", "sha256": "nothex", "size": 1}],
            [{"path": "ok.txt", "sha256": sha(b"x"), "size": 1, "extra": True}],
            [{"path": "ok.txt", "sha256": sha(b"x"), "size": -1}],
            [{"path": "ok.txt", "sha256": sha(b"x"), "size": 1},
             {"path": "ok.txt", "sha256": sha(b"x"), "size": 1}],
        ]
        for entries in cases:
            self.manifest(entries)
            with self.assertRaises(RestoreError):
                read_manifest(self.snapshot)

    def test_a_missing_empty_or_huge_manifest_is_refused(self):
        with self.assertRaises(RestoreError):
            read_manifest(self.snapshot)
        self.manifest([])
        with self.assertRaises(RestoreError):
            read_manifest(self.snapshot)
        (self.snapshot / "files.json").write_text("x" * (1024 * 1024 + 1), encoding="utf-8")
        with self.assertRaises(RestoreError):
            read_manifest(self.snapshot)

    def test_a_symlinked_source_blocks_the_plan(self):
        entry = self.write("notes.txt", b"hello")
        self.manifest([entry])
        real = self.base / "real.txt"
        real.write_bytes(b"hello")
        (self.snapshot / "notes.txt").unlink()
        (self.snapshot / "notes.txt").symlink_to(real)
        plan = plan_restore(self.snapshot, self.target)
        self.assertEqual(plan["state"], "blocked")
        self.assertIn("regular file", " ".join(plan["reasons"]))


class ApplyTests(Fixture):
    def _ready(self):
        entries = [self.write("notes.txt", b"hello"), self.write("cfg/app.ini", b"[a]\n1\n")]
        self.manifest(entries)
        return plan_restore(self.snapshot, self.target)

    def test_a_confirmed_plan_writes_and_deletes_nothing(self):
        plan = self._ready()
        self.target.mkdir()
        (self.target / "keep.txt").write_text("keep", encoding="utf-8")
        result = apply_restore(plan, self.snapshot, self.target, plan["plan_digest"])
        self.assertEqual(result["state"], "ok")
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["deleted"], [])
        self.assertEqual((self.target / "notes.txt").read_bytes(), b"hello")
        self.assertEqual((self.target / "cfg/app.ini").read_bytes(), b"[a]\n1\n")
        self.assertEqual((self.target / "keep.txt").read_text(encoding="utf-8"), "keep")
        self.assertIn("nothing was deleted", describe_restore(result))

    def test_a_wrong_confirmation_writes_nothing(self):
        plan = self._ready()
        with self.assertRaises(RestoreError):
            apply_restore(plan, self.snapshot, self.target, "0" * 64)
        self.assertFalse(self.target.exists())

    def test_a_tampered_plan_is_refused(self):
        plan = self._ready()
        plan["files"][0]["sha256"] = sha(b"something else")
        with self.assertRaises(RestoreError):
            apply_restore(plan, self.snapshot, self.target, plan["plan_digest"])

    def test_a_source_that_changed_after_the_plan_is_refused(self):
        plan = self._ready()
        (self.snapshot / "notes.txt").write_bytes(b"changed later")
        with self.assertRaises(RestoreError):
            apply_restore(plan, self.snapshot, self.target, plan["plan_digest"])
        self.assertFalse(self.target.exists())

    def test_an_unverified_plan_cannot_be_applied(self):
        blocked = {"state": "blocked", "executes": False, "files": [], "plan_digest": "",
                   "reasons": ["nope"]}
        with self.assertRaises(RestoreError):
            apply_restore(blocked, self.snapshot, self.target, "")
        with self.assertRaises(RestoreError):
            apply_restore({"state": "ok", "executes": True, "files": [], "plan_digest": "x"},
                          self.snapshot, self.target, "x")

    def test_a_symlinked_destination_is_refused(self):
        plan = self._ready()
        self.target.mkdir()
        outside = self.base / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        (self.target / "notes.txt").symlink_to(outside)
        with self.assertRaises(RestoreError):
            apply_restore(plan, self.snapshot, self.target, plan["plan_digest"])
        self.assertEqual(outside.read_text(encoding="utf-8"), "outside")

    def test_applying_twice_is_idempotent(self):
        plan = self._ready()
        first = apply_restore(plan, self.snapshot, self.target, plan["plan_digest"])
        second = apply_restore(plan, self.snapshot, self.target, plan["plan_digest"])
        self.assertEqual(first["count"], second["count"])
        self.assertEqual((self.target / "notes.txt").read_bytes(), b"hello")

    def test_a_relative_target_root_is_refused(self):
        plan = self._ready()
        with self.assertRaises(RestoreError):
            apply_restore(plan, self.snapshot, "relative/root", plan["plan_digest"])

    def test_describe_refuses_a_plan_that_claims_execution(self):
        with self.assertRaises(ValueError):
            describe_restore({"state": "ok", "executes": True, "plan_digest": "x", "files": []})
        with self.assertRaises(ValueError):
            describe_restore({"state": "weird"})


if __name__ == "__main__":
    unittest.main()
