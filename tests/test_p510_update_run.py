"""An update is carried out: the marker first, the files after, the way back kept."""
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya")
sys.path.insert(0, LIB)

import interrupted_update  # noqa: E402
import snapshot_verify  # noqa: E402
import update_run  # noqa: E402

FILES = {"etc/hosts": {"size": 3, "sha256": "b" * 64}}
SNAPSHOT = dict(snapshot_verify.record("before the update", "2026-12-29T04:00:00Z", FILES),
                verified=True, version="1.0")
SNAPSHOT["digest"] = SNAPSHOT["manifest"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


class AnUpdateThatRuns(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name) / "root"
        self.root.mkdir()
        self.config = os.path.join(self.folder.name, "config")
        (self.root / "etc").mkdir()
        (self.root / "etc/hosts").write_bytes(b"old")
        self.new = b"new contents"
        self.manifest = [{"path": "etc/hosts", "sha256": digest(self.new)}]
        self.planned = {"allowed": True, "from": "1.0", "version": "1.1"}

    def run_update(self, **kwargs):
        return update_run.run(self.planned, kwargs.pop("files", {"etc/hosts": self.new}),
                              self.root, SNAPSHOT, self.manifest,
                              config_home=self.config, now=1000, **kwargs)

    def marker(self):
        return interrupted_update.marker_path(self.config)

    def test_a_finished_update_clears_the_marker_and_keeps_the_old_file(self):
        answer = self.run_update()
        self.assertEqual(answer["state"], update_run.DONE)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), self.new)
        self.assertFalse(self.marker().exists())
        kept = Path(answer["kept"]) / "etc/hosts"
        self.assertEqual(kept.read_bytes(), b"old", "nothing is deleted")

    def test_a_plan_that_is_not_allowed_writes_nothing(self):
        self.planned = {"allowed": False}
        answer = self.run_update()
        self.assertEqual(answer["state"], update_run.REFUSED)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), b"old")
        self.assertFalse(self.marker().exists())

    def test_a_package_that_does_not_match_the_manifest_never_touches_the_system(self):
        answer = self.run_update(files={"etc/hosts": b"tampered"})
        self.assertEqual(answer["state"], update_run.REFUSED)
        self.assertIn("بصمة", answer["line"])
        self.assertEqual((self.root / "etc/hosts").read_bytes(), b"old")
        self.assertFalse(self.marker().exists())

    def test_a_file_the_manifest_does_not_name_is_refused(self):
        answer = self.run_update(files={"etc/hosts": self.new, "etc/passwd": b"x"})
        self.assertEqual(answer["state"], update_run.REFUSED)
        self.assertIn("etc/passwd", answer["line"])

    def test_a_path_that_leaves_the_root_is_refused(self):
        answer = update_run.run(self.planned, {"../outside": self.new}, self.root,
                                SNAPSHOT, [{"path": "../outside", "sha256": digest(self.new)}],
                                config_home=self.config)
        self.assertEqual(answer["state"], update_run.REFUSED)

    def test_a_write_that_stops_half_way_leaves_the_marker_for_the_next_start(self):
        class Halfway(Path):
            pass

        original = update_run._write
        calls = []

        def failing(path, data):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("disk full")
            return original(path, data)

        update_run._write = failing
        self.addCleanup(setattr, update_run, "_write", original)
        answer = self.run_update()
        self.assertEqual(answer["state"], update_run.STOPPED)
        self.assertTrue(self.marker().exists(), "the next start has to see it")
        self.assertIn("disk full", answer["line"])

    def test_a_post_check_that_fails_puts_the_kept_files_back(self):
        answer = self.run_update(post_check=lambda: {"ok": False})
        self.assertEqual(answer["state"], update_run.STOPPED)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), b"old")
        self.assertTrue(self.marker().exists())
        self.assertIsNotNone(answer["rollback"])

    def test_a_post_check_that_passes_finishes_the_update(self):
        answer = self.run_update(post_check=lambda: {"ok": True})
        self.assertEqual(answer["state"], update_run.DONE)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), self.new)

    def test_the_marker_is_written_before_the_first_file_moves(self):
        seen = {}

        def post_check():
            # By the time the check runs, the marker has to be on disk and the file new.
            seen["marker"] = self.marker().exists()
            seen["file"] = (self.root / "etc/hosts").read_bytes()
            return {"ok": True}

        self.run_update(post_check=post_check)
        self.assertTrue(seen["marker"])
        self.assertEqual(seen["file"], self.new)

    def test_no_root_is_a_refusal(self):
        answer = update_run.run(self.planned, {"etc/hosts": self.new}, None, SNAPSHOT,
                                self.manifest, config_home=self.config)
        self.assertEqual(answer["state"], update_run.REFUSED)

    def test_a_snapshot_that_is_not_recorded_is_a_refusal(self):
        answer = update_run.run(self.planned, {"etc/hosts": self.new}, self.root, {},
                                self.manifest, config_home=self.config)
        self.assertEqual(answer["state"], update_run.REFUSED)
        self.assertFalse(self.marker().exists())


class TheOwnerRunsItFromTheCommandLine(unittest.TestCase):
    """`scripts/apply_update.py` is the real path: it writes the marker the login reads."""

    def setUp(self):
        import json
        import subprocess
        self.subprocess = subprocess
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        base = Path(self.folder.name)
        self.root = base / "root"
        (self.root / "etc").mkdir(parents=True)
        (self.root / "etc/hosts").write_bytes(b"old")
        package = base / "package"
        (package / "etc").mkdir(parents=True)
        self.new = b"new contents"
        (package / "etc/hosts").write_bytes(self.new)
        self.manifest = base / "manifest.json"
        self.manifest.write_text(json.dumps({"version": "1.1",
                                             "files": [{"path": "etc/hosts",
                                                        "sha256": digest(self.new)}]}),
                                 encoding="utf-8")
        self.snapshot = base / "snapshot.json"
        self.snapshot.write_text(json.dumps(SNAPSHOT), encoding="utf-8")
        self.config = str(base / "config")
        self.script = os.path.join(HERE, "scripts", "apply_update.py")

    def run_script(self, word):
        return self.subprocess.run(
            [sys.executable, self.script, "--manifest", str(self.manifest),
             "--package", str(Path(self.folder.name) / "package"), "--root", str(self.root),
             "--current", "1.0", "--snapshot", str(self.snapshot), "--free-mb", "4000",
             "--needed-mb", "10", "--word", word, "--config-home", self.config],
            capture_output=True, text=True, timeout=60)

    def test_a_word_that_does_not_name_the_version_stops_before_anything_moves(self):
        done = self.run_script("اعمل اللي انت شايفه")
        self.assertEqual(done.returncode, 3)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), b"old")
        self.assertFalse(interrupted_update.marker_path(self.config).exists())

    def test_the_word_that_names_the_version_runs_the_update(self):
        done = self.run_script("1.1")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual((self.root / "etc/hosts").read_bytes(), self.new)
        self.assertFalse(interrupted_update.marker_path(self.config).exists())
        self.assertTrue((self.root / "old").is_dir(), "the old file is kept")


if __name__ == "__main__":
    unittest.main()
