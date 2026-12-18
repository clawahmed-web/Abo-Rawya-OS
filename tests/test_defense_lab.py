import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(ROOT))
from defense_lab import LAB_PACKAGES, MAX_FILE_BYTES, LabError, file_integrity, tool_inventory
from package_inventory import ReviewError


class DefenseLabTests(unittest.TestCase):
    def test_allowlisted_inventory_only_and_unknown(self):
        present = tool_inventory(lambda: {"clamav", "unrelated-package"})
        self.assertEqual(set(present), set(LAB_PACKAGES))
        self.assertEqual(present["clamav"], "installed")
        self.assertEqual(present["lynis"], "not-installed")
        def failed():
            raise ReviewError("not available")
        self.assertEqual(set(tool_inventory(failed).values()), {"unknown"})

    def test_real_digest_match_mismatch_and_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.txt"
            path.write_bytes(b"abc")
            digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
            self.assertEqual(file_integrity(path), {"digest": digest, "bytes": 3, "outcome": "computed"})
            self.assertEqual(file_integrity(path, digest.upper())["outcome"], "match")
            self.assertEqual(file_integrity(path, "0" * 64)["outcome"], "mismatch")
            self.assertEqual(path.read_bytes(), b"abc")

    def test_empty_and_invalid_expected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty"
            path.touch()
            self.assertEqual(file_integrity(path)["digest"], hashlib.sha256(b"").hexdigest())
            for value in ("not-a-digest", "x" * 64, "a" * 65, None):
                with self.subTest(value=value), self.assertRaisesRegex(LabError, "invalid-digest"):
                    file_integrity(path, value)
        with self.assertRaisesRegex(LabError, "invalid-path"):
            file_integrity("relative.txt")

    def test_nonregular_symlink_and_oversize_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / "fixture"
            file.write_bytes(b"a")
            link = root / "link"
            link.symlink_to(file)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            for path in (root, link, fifo):
                with self.subTest(path=path), self.assertRaisesRegex(LabError, "not-regular"):
                    file_integrity(path)
            big = root / "big"
            with big.open("wb") as handle:
                handle.truncate(MAX_FILE_BYTES + 1)
            with self.assertRaisesRegex(LabError, "too-large"):
                file_integrity(big)
            with self.assertRaisesRegex(LabError, "unreadable"):
                file_integrity(root / "missing")

    def test_reject_modified_file_during_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changing"
            path.write_bytes(b"abc")
            read = os.read
            def modified(fd, size):
                data = read(fd, size)
                if data:
                    path.write_bytes(b"different")
                return data
            with patch("defense_lab.os.read", side_effect=modified):
                with self.assertRaisesRegex(LabError, "changed"):
                    file_integrity(path)

    def test_cli_fixed_operations(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "file with spaces.txt"
            path.write_bytes(b"abc")
            run = subprocess.run([sys.executable, str(ROOT / "defense_lab.py"), "integrity",
                                  str(path), hashlib.sha256(b"abc").hexdigest()],
                                 capture_output=True, text=True, check=True, timeout=5)
            self.assertEqual(json.loads(run.stdout)["outcome"], "match")
            invalid = subprocess.run([sys.executable, str(ROOT / "defense_lab.py"), "unknown"],
                                     capture_output=True, text=True, timeout=5)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertEqual(json.loads(invalid.stdout)["error"], "invalid-operation")


if __name__ == "__main__":
    unittest.main()
