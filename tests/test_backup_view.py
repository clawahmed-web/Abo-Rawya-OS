"""A backup is only a backup if the file is really there and really matches its record.

These tests write into a temporary directory and nothing else: the archive, its
record, a tampered copy, and a deleted one. What they protect is the three claims
the page makes - the path, the size, the digest - and the refusal to call a
backup good on the strength of a name.
"""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import backup_view  # noqa: E402
import snapshot_verify  # noqa: E402


class Box(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="abo-rawya-backup-"))
        self.source = self.root / "config"
        self.source.mkdir()
        (self.source / "preferences.json").write_text('{"theme": "aurora"}', encoding="utf-8")
        (self.source / "notes.txt").write_text("hello", encoding="utf-8")
        self.target = self.root / "backups"

    def create(self, **kwargs):
        return backup_view.create(self.source, self.target, **kwargs)


class Create(Box):
    def test_the_file_is_really_written_and_named(self):
        made = self.create(name="abo-rawya-20270102-012000.tar.gz")
        path = Path(made["path"])
        self.assertTrue(path.is_file())
        self.assertEqual(path.parent, self.target)
        self.assertEqual(made["name"], "abo-rawya-20270102-012000.tar.gz")

    def test_the_size_is_the_size_of_that_file(self):
        made = self.create(name="a.tar.gz")
        self.assertEqual(made["bytes"], Path(made["path"]).stat().st_size)
        self.assertGreater(made["bytes"], 0)

    def test_the_digest_is_the_digest_of_that_file(self):
        made = self.create(name="a.tar.gz")
        on_disk = hashlib.sha256(Path(made["path"]).read_bytes()).hexdigest()
        self.assertEqual(made["sha256"], on_disk)
        self.assertEqual(len(made["sha256"]), 64)

    def test_the_archive_really_holds_the_files_it_says(self):
        import tarfile
        made = self.create(name="a.tar.gz")
        with tarfile.open(made["path"], "r:gz") as bundle:
            names = sorted(bundle.getnames())
        self.assertEqual(names, ["notes.txt", "preferences.json"])
        self.assertEqual(made["files"], 2)

    def test_the_record_beside_it_verifies(self):
        made = self.create(name="a.tar.gz")
        record = json.loads((self.target / backup_view.MANIFEST).read_text(encoding="utf-8"))
        self.assertEqual(record["name"], "a.tar.gz")
        verdict = snapshot_verify.verify(
            record, {"a.tar.gz": {"size": made["bytes"], "sha256": made["sha256"]}})
        self.assertTrue(verdict["ok"])

    def test_a_second_backup_with_one_name_is_refused(self):
        self.create(name="a.tar.gz")
        with self.assertRaises(ValueError):
            self.create(name="a.tar.gz")
        # The first one is untouched: nothing was overwritten.
        self.assertTrue((self.target / "a.tar.gz").is_file())

    def test_a_name_that_is_a_path_is_refused(self):
        for bad in ("../escape.tar.gz", "sub/dir.tar.gz", "plain.json"):
            with self.assertRaises(ValueError):
                self.create(name=bad)

    def test_a_source_that_is_not_there_is_refused(self):
        with self.assertRaises(ValueError):
            backup_view.create(self.root / "missing", self.target, name="a.tar.gz")

    def test_the_default_name_carries_the_time_it_was_taken(self):
        name = backup_view.archive_name(now=1767000000)
        self.assertTrue(name.startswith("abo-rawya-"))
        self.assertTrue(name.endswith(backup_view.SUFFIX))


class Latest(Box):
    def test_a_machine_with_no_backup_says_so(self):
        self.assertIsNone(backup_view.latest(self.target))

    def test_a_sound_backup_comes_back_ok_with_its_numbers(self):
        made = self.create(name="a.tar.gz")
        found = backup_view.latest(self.target)
        self.assertEqual(found["state"], "ok")
        self.assertEqual(found["bytes"], made["bytes"])
        self.assertEqual(found["sha256"], made["sha256"])

    def test_a_backup_file_that_was_removed_is_not_ok(self):
        made = self.create(name="a.tar.gz")
        Path(made["path"]).unlink()
        self.assertEqual(backup_view.latest(self.target)["state"], "missing")

    def test_a_backup_file_that_was_changed_is_not_ok(self):
        made = self.create(name="a.tar.gz")
        path = Path(made["path"])
        path.write_bytes(path.read_bytes() + b"x")
        self.assertEqual(backup_view.latest(self.target)["state"], "changed")

    def test_a_record_edited_after_the_fact_is_not_ok(self):
        made = self.create(name="a.tar.gz")
        manifest = self.target / backup_view.MANIFEST
        record = json.loads(manifest.read_text(encoding="utf-8"))
        record["entries"]["a.tar.gz"]["size"] = 1
        manifest.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(backup_view.latest(self.target)["state"], "manifest_broken")

    def test_a_record_that_is_not_json_is_not_a_backup(self):
        self.target.mkdir(parents=True)
        (self.target / backup_view.MANIFEST).write_text("not json", encoding="utf-8")
        self.assertIsNone(backup_view.latest(self.target))


class Screen(Box):
    def test_the_page_says_where_backups_go_before_any_exists(self):
        screen = backup_view.screen(self.target, "en")
        self.assertEqual(screen["state"], "none")
        self.assertEqual(screen["rows"], [])
        self.assertIn(str(self.target), screen["where"])
        self.assertEqual(screen["empty"], "No backup has been made on this machine yet.")

    def test_the_page_shows_the_path_the_size_and_the_digest(self):
        made = self.create(name="a.tar.gz")
        screen = backup_view.screen(self.target, "en")
        self.assertEqual(screen["path"], made["path"])
        self.assertEqual(screen["bytes"], made["bytes"])
        values = [row["value"] for row in screen["rows"]]
        self.assertIn("{} bytes".format(made["bytes"]), values)
        self.assertIn("Size", [row["label"] for row in screen["rows"]])
        self.assertIn("SHA-256", [row["label"] for row in screen["rows"]])
        self.assertTrue(any(made["sha256"][:32] in value for value in values))

    def test_a_broken_backup_is_not_reported_as_a_good_one(self):
        made = self.create(name="a.tar.gz")
        Path(made["path"]).unlink()
        screen = backup_view.screen(self.target, "en")
        self.assertEqual(screen["state"], "missing")
        self.assertEqual(screen["verdict"], "The file this record names is not on disk any more.")

    def test_the_page_speaks_arabic(self):
        made = self.create(name="a.tar.gz")
        screen = backup_view.screen(self.target, "ar")
        self.assertEqual(screen["title"], "النسخ الاحتياطي")
        self.assertEqual(screen["verdict"], "الملف اللي على القرص لسه مطابق للسجل اللي اتكتب معاه.")
        self.assertIn("بايت", " ".join(row["value"] for row in screen["rows"]))

    def test_a_language_it_does_not_have_is_refused(self):
        with self.assertRaises(ValueError):
            backup_view.words("fr")


if __name__ == "__main__":
    unittest.main()
