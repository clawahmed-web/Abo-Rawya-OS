import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from recovery_snapshots import (collect_recovery_snapshots, describe_recovery_snapshots, parse_snapshot_manifest)


def manifest_bytes(entries):
    return json.dumps(entries).encode("utf-8")


class ParseSnapshotManifestTests(unittest.TestCase):
    def test_accepts_a_bounded_manifest(self):
        entries = parse_snapshot_manifest(
            manifest_bytes([
                {"id": "2026-12-01-001", "created_at": 1764547200, "size_bytes": 2048, "label": "Before driver update"},
                {"id": "snap_2", "created_at": 1764633600, "size_bytes": 0},
            ])
        )
        self.assertEqual([entry["id"] for entry in entries], ["2026-12-01-001", "snap_2"])
        self.assertEqual(entries[1]["label"], "")

    def test_rejects_duplicate_ids(self):
        payload = manifest_bytes([
            {"id": "same", "created_at": 1, "size_bytes": 1},
            {"id": "same", "created_at": 2, "size_bytes": 2},
        ])
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(payload)

    def test_rejects_unsafe_ids(self):
        for bad in ("../escape", "/abs", "a" * 65, "", "has space", "dot.dot/slash"):
            with self.subTest(bad=bad):
                payload = manifest_bytes([{"id": bad, "created_at": 1, "size_bytes": 1}])
                with self.assertRaises(ValueError):
                    parse_snapshot_manifest(payload)

    def test_rejects_wrong_types_and_negative_numbers(self):
        cases = [
            {"id": "ok", "created_at": -1, "size_bytes": 1},
            {"id": "ok", "created_at": 1.5, "size_bytes": 1},
            {"id": "ok", "created_at": True, "size_bytes": 1},
            {"id": "ok", "created_at": 1, "size_bytes": "12"},
            {"id": "ok", "created_at": 1, "size_bytes": 1, "label": 5},
        ]
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    parse_snapshot_manifest(manifest_bytes([case]))

    def test_rejects_non_list_and_broken_json(self):
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(b'{"id": "x"}')
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(b'[{"id": "x",}')
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(b'')

    def test_rejects_oversized_and_too_many_entries(self):
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(manifest_bytes([{"id": "x", "created_at": 1, "size_bytes": 1}]), max_bytes=8)
        many = [{"id": "s{}".format(index), "created_at": index, "size_bytes": 1} for index in range(300)]
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(manifest_bytes(many))

    def test_rejects_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            parse_snapshot_manifest(b'[{"id": "a", "id": "b", "created_at": 1, "size_bytes": 1}]')


class CollectRecoverySnapshotsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "recovery"
        self.root.mkdir()

    def write_manifest(self, entries):
        (self.root / "manifest.json").write_bytes(manifest_bytes(entries))

    def test_missing_root_is_unavailable_not_empty(self):
        summary = collect_recovery_snapshots(str(Path(self.temp.name) / "absent"))
        self.assertEqual(summary["state"], "unavailable")
        self.assertEqual(summary["snapshots"], [])
        self.assertIn("does not exist", summary["reason"])

    def test_root_that_is_a_symlink_is_refused(self):
        link = Path(self.temp.name) / "link"
        os.symlink(self.root, link)
        summary = collect_recovery_snapshots(str(link))
        self.assertEqual(summary["state"], "unavailable")
        self.assertIn("symbolic link", summary["reason"])

    def test_missing_manifest_is_reported(self):
        summary = collect_recovery_snapshots(str(self.root))
        self.assertEqual(summary["state"], "unavailable")
        self.assertIn("no snapshot manifest", summary["reason"])

    def test_reports_age_size_and_missing_directories(self):
        (self.root / "newest").mkdir()
        self.write_manifest([
            {"id": "oldest", "created_at": 1764000000, "size_bytes": 1000, "label": "first"},
            {"id": "newest", "created_at": 1765000000, "size_bytes": 2000, "label": "second"},
        ])
        summary = collect_recovery_snapshots(str(self.root), now=1765008640)
        self.assertEqual(summary["state"], "ok")
        self.assertEqual([item["id"] for item in summary["snapshots"]], ["newest", "oldest"])
        self.assertEqual(summary["total_bytes"], 3000)
        self.assertEqual(summary["snapshots"][0]["age_days"], 0.1)
        self.assertTrue(summary["snapshots"][0]["directory_present"])
        self.assertFalse(summary["snapshots"][1]["directory_present"])
        self.assertEqual(summary["missing_directories"], ["oldest"])

    def test_future_timestamp_is_flagged(self):
        self.write_manifest([{"id": "ahead", "created_at": 1765008640 + 7200, "size_bytes": 5}])
        summary = collect_recovery_snapshots(str(self.root), now=1765008640)
        self.assertTrue(summary["snapshots"][0]["future_timestamp"])
        self.assertLess(summary["snapshots"][0]["age_days"], 0)

    def test_symlinked_snapshot_directory_is_not_counted_as_present(self):
        real = Path(self.temp.name) / "elsewhere"
        real.mkdir()
        os.symlink(real, self.root / "linked")
        self.write_manifest([{"id": "linked", "created_at": 1765000000, "size_bytes": 10}])
        summary = collect_recovery_snapshots(str(self.root), now=1765008640)
        self.assertFalse(summary["snapshots"][0]["directory_present"])

    def test_reading_never_changes_the_directory(self):
        (self.root / "kept").mkdir()
        self.write_manifest([{"id": "kept", "created_at": 1765000000, "size_bytes": 10}])
        before = sorted((path.name, path.stat().st_mtime_ns) for path in self.root.iterdir())
        collect_recovery_snapshots(str(self.root), now=1765008640)
        after = sorted((path.name, path.stat().st_mtime_ns) for path in self.root.iterdir())
        self.assertEqual(before, after)

    def test_broken_manifest_is_unavailable(self):
        (self.root / "manifest.json").write_bytes(b"{not json")
        summary = collect_recovery_snapshots(str(self.root))
        self.assertEqual(summary["state"], "unavailable")
        self.assertEqual(summary["snapshots"], [])

    def test_rejects_bad_limits_and_now(self):
        with self.assertRaises(ValueError):
            collect_recovery_snapshots(str(self.root), max_bytes=0)
        with self.assertRaises(ValueError):
            collect_recovery_snapshots(str(self.root), max_entries=-2)
        with self.assertRaises(ValueError):
            collect_recovery_snapshots(str(self.root), now="now")
        with self.assertRaises(ValueError):
            collect_recovery_snapshots("")


class DescribeRecoverySnapshotsTests(unittest.TestCase):
    def test_describes_ok_and_unavailable(self):
        self.assertIn("No local recovery snapshots", describe_recovery_snapshots({"state": "ok", "snapshots": []}))
        sentence = describe_recovery_snapshots({
            "state": "ok",
            "snapshots": [{"id": "newest", "age_days": 1.5}],
        })
        self.assertIn("1 recovery snapshot", sentence)
        self.assertIn("newest", sentence)
        unavailable = describe_recovery_snapshots({"state": "unavailable", "reason": "the snapshot root does not exist"})
        self.assertIn("unavailable", unavailable)
        with self.assertRaises(ValueError):
            describe_recovery_snapshots({"state": "other"})
        with self.assertRaises(ValueError):
            describe_recovery_snapshots("nope")


if __name__ == "__main__":
    unittest.main()
