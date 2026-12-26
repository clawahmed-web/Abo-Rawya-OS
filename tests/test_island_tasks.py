"""Tasks the island shows: adding, finishing, pruning, and real transfers."""
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import island_tasks  # noqa: E402


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.store = Path(self.dir.name) / "tasks.json"

    def test_add_and_read_back(self):
        task = island_tasks.add("install.iso", total=100, path=self.store)
        tasks = island_tasks.load(self.store)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["id"], task)
        self.assertEqual(tasks[0]["state"], island_tasks.RUNNING)
        self.assertIsNone(tasks[0]["progress"])

    def test_progress_then_done(self):
        task = island_tasks.add("install.iso", path=self.store)
        island_tasks.update(task, path=self.store, progress=0.5)
        self.assertEqual(island_tasks.load(self.store)[0]["progress"], 0.5)
        island_tasks.finish(task, path=self.store, detail="/tmp/install.iso")
        finished = island_tasks.load(self.store)[0]
        self.assertEqual(finished["state"], island_tasks.DONE)
        self.assertEqual(finished["progress"], 1.0)
        self.assertEqual(finished["detail"], "/tmp/install.iso")

    def test_failure_keeps_the_task_visible(self):
        task = island_tasks.add("broken", path=self.store)
        island_tasks.finish(task, state=island_tasks.FAILED, detail="timeout", path=self.store)
        failed = island_tasks.load(self.store)[0]
        self.assertEqual(failed["state"], island_tasks.FAILED)
        self.assertIsNone(failed["progress"])

    def test_prune_drops_old_finished_tasks_only(self):
        running = island_tasks.add("running", path=self.store)
        done = island_tasks.add("done", path=self.store)
        island_tasks.finish(done, path=self.store)
        tasks = island_tasks.load(self.store)
        for task in tasks:
            if task["id"] == done:
                task["updated"] = 0
        island_tasks._write(tasks, self.store)
        kept = island_tasks.prune(max_age=60, path=self.store)
        self.assertEqual([task["id"] for task in kept], [running])

    def test_remove(self):
        task = island_tasks.add("gone", path=self.store)
        island_tasks.remove(task, path=self.store)
        self.assertEqual(island_tasks.load(self.store), [])

    def test_corrupt_store_is_empty_not_a_crash(self):
        self.store.write_text("{not json", encoding="utf-8")
        self.assertEqual(island_tasks.load(self.store), [])

    def test_concurrent_writers_leave_valid_json(self):
        def writer(index):
            for _ in range(10):
                island_tasks.add(f"task-{index}", path=self.store)

        threads = [threading.Thread(target=writer, args=(index,)) for index in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        tasks = json.loads(self.store.read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 40)


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.store = self.root / "tasks.json"
        self.target = self.root / "downloads"

    def test_local_file_is_copied_and_reported(self):
        source = self.root / "report.txt"
        source.write_bytes(b"x" * 4096)
        task = island_tasks.add("report.txt", path=self.store)
        finished = island_tasks.transfer(str(source), destination=self.target, task_id=task, path=self.store)
        self.assertEqual(finished.read_bytes(), source.read_bytes())
        record = island_tasks.load(self.store)[0]
        self.assertEqual(record["state"], island_tasks.DONE)
        self.assertEqual(record["progress"], 1.0)
        self.assertEqual(record["total"], 4096)
        self.assertFalse((self.target / "report.txt.part").exists())

    def test_existing_file_is_not_overwritten(self):
        (self.target).mkdir()
        (self.target / "report.txt").write_bytes(b"old")
        source = self.root / "report.txt"
        source.write_bytes(b"new")
        island_tasks.transfer(str(source), destination=self.target, path=self.store)
        self.assertEqual((self.target / "report.txt").read_bytes(), b"old")
        self.assertEqual((self.target / "report (2).txt").read_bytes(), b"new")

    def test_failed_transfer_leaves_no_partial_file(self):
        task = island_tasks.add("missing", path=self.store)
        with self.assertRaises(OSError):
            island_tasks.transfer(str(self.root / "missing.bin"), destination=self.target,
                                  task_id=task, path=self.store)
        record = island_tasks.load(self.store)[0]
        self.assertEqual(record["state"], island_tasks.FAILED)
        self.assertEqual(list(self.target.glob("*.part")), [])

    def test_download_reports_progress_from_content_length(self):
        class Response:
            def __init__(self):
                self.headers = {"Content-Length": "8"}
                self.chunks = [b"abcd", b"efgh"]

            def read(self, _size):
                return self.chunks.pop(0) if self.chunks else b""

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        task = island_tasks.add("file.bin", path=self.store)
        island_tasks.transfer("https://example.test/file.bin", destination=self.target,
                              task_id=task, opener=lambda _url: Response(), path=self.store)
        self.assertEqual((self.target / "file.bin").read_bytes(), b"abcdefgh")
        record = island_tasks.load(self.store)[0]
        self.assertEqual(record["state"], island_tasks.DONE)
        self.assertEqual(record["total"], 8)

    def test_names_are_sanitised(self):
        self.assertEqual(island_tasks.safe_name("../../etc/passwd"), "etc_passwd")
        self.assertTrue(island_tasks.safe_name("ملف عربي.pdf").endswith(".pdf"))
        self.assertEqual(island_tasks.safe_name(""), "download")


if __name__ == "__main__":
    unittest.main()
