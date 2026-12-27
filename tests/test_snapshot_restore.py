"""A snapshot is restorable only when its two records agree.

The inventory says a snapshot exists and how big it is; the snapshot's own file
manifest lists the files. A restore plan is produced only when both agree, and it
never executes by itself.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from snapshot_restore import (describe_snapshot_restore, plan_snapshot_restore,
                              select_snapshot)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class SnapshotFixture(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.root = Path(self._dir.name)
        self.target = self.root / "target"

    def make(self, snapshot_id="snap-1", files=None, recorded_size=None, present=True):
        files = files if files is not None else {"notes.txt": b"hello"}
        directory = self.root / snapshot_id
        directory.mkdir(parents=True, exist_ok=True)
        entries = []
        for name, data in files.items():
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            entries.append({"path": name, "sha256": sha(data), "size": len(data)})
        (directory / "files.json").write_text(json.dumps(entries), encoding="utf-8")
        total = sum(len(data) for data in files.values()) if recorded_size is None else recorded_size
        manifest = [{"id": snapshot_id, "created_at": 1764547200, "size_bytes": total, "label": "before"}]
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        if not present:
            import shutil
            shutil.rmtree(directory)
        return snapshot_id


class SelectionTests(SnapshotFixture):
    def test_a_recorded_present_snapshot_is_selected(self):
        snapshot_id = self.make()
        selection = select_snapshot(str(self.root), snapshot_id)
        self.assertEqual(selection["state"], "ok")
        self.assertEqual(selection["snapshot"]["id"], snapshot_id)

    def test_an_unrecorded_snapshot_is_refused(self):
        self.make("snap-1")
        selection = select_snapshot(str(self.root), "snap-2")
        self.assertEqual(selection["state"], "blocked")
        self.assertIn("not recorded", selection["reason"])

    def test_a_missing_inventory_is_blocked_not_empty(self):
        selection = select_snapshot(str(self.root), "snap-1")
        self.assertEqual(selection["state"], "blocked")
        self.assertIn("no snapshot manifest", selection["reason"])

    def test_a_missing_directory_is_blocked(self):
        snapshot_id = self.make("snap-1", present=False)
        selection = select_snapshot(str(self.root), snapshot_id)
        self.assertEqual(selection["state"], "blocked")
        self.assertIn("missing", selection["reason"])

    def test_an_unsafe_id_is_refused_before_any_read(self):
        for bad in ("../escape", "", "a/b", "x" * 80, 7, None):
            with self.assertRaises(ValueError):
                select_snapshot(str(self.root), bad)
        with self.assertRaises(ValueError):
            select_snapshot("", "snap-1")


class PlanTests(SnapshotFixture):
    def test_matching_records_produce_an_unexecuted_plan(self):
        snapshot_id = self.make(files={"notes.txt": b"hello", "cfg/a.ini": b"[x]\n"})
        result = plan_snapshot_restore(str(self.root), snapshot_id, str(self.target))
        self.assertEqual(result["state"], "ok")
        self.assertFalse(result["plan"]["executes"])
        self.assertEqual(len(result["plan"]["files"]), 2)
        self.assertEqual(len(result["plan"]["plan_digest"]), 64)
        self.assertFalse(self.target.exists(), "planning must not create the target")
        self.assertIn("explicit confirmation", describe_snapshot_restore(result))

    def test_records_that_disagree_block_the_plan(self):
        snapshot_id = self.make(recorded_size=9999)
        result = plan_snapshot_restore(str(self.root), snapshot_id, str(self.target))
        self.assertEqual(result["state"], "blocked")
        self.assertIn("disagree", " ".join(result["reasons"]) if result["reasons"] else "")
        self.assertIn("cannot be restored", describe_snapshot_restore(result))

    def test_a_damaged_file_manifest_blocks_the_plan(self):
        snapshot_id = self.make()
        (self.root / snapshot_id / "files.json").write_text('{"not": "a list"}', encoding="utf-8")
        result = plan_snapshot_restore(str(self.root), snapshot_id, str(self.target))
        self.assertEqual(result["state"], "blocked")
        self.assertTrue(result["reasons"])

    def test_a_changed_file_blocks_the_plan(self):
        snapshot_id = self.make()
        (self.root / snapshot_id / "notes.txt").write_bytes(b"tampered")
        result = plan_snapshot_restore(str(self.root), snapshot_id, str(self.target))
        self.assertEqual(result["state"], "blocked")
        self.assertIn("does not match the hash", " ".join(result["reasons"]))

    def test_a_symlinked_snapshot_directory_is_refused(self):
        snapshot_id = self.make()
        directory = self.root / snapshot_id
        real = self.root / "real"
        directory.rename(real)
        directory.symlink_to(real)
        selection = select_snapshot(str(self.root), snapshot_id)
        self.assertEqual(selection["state"], "blocked")
        result = plan_snapshot_restore(str(self.root), snapshot_id, str(self.target))
        self.assertEqual(result["state"], "blocked")
        self.assertTrue(result["reasons"])

    def test_describe_refuses_a_result_it_did_not_make(self):
        with self.assertRaises(ValueError):
            describe_snapshot_restore({"state": "ok"})
        with self.assertRaises(ValueError):
            describe_snapshot_restore({"state": "ok", "snapshot": "x",
                                       "plan": {"executes": True, "files": []}})


if __name__ == "__main__":
    unittest.main()
