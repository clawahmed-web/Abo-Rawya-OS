import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_identity import identify
from exe_scan import scan_exe


class ScanTests(unittest.TestCase):
    def test_scan_requires_verified_content_and_explicit_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "reviewed.exe"
            p.write_bytes(b"reviewed fixture")
            expected = identify(p).sha256
            calls = []
            def runner(args, **kwargs):
                calls.append((args, kwargs))
                return subprocess.CompletedProcess(args, 0, str(p) + ": OK\n", "")
            self.assertEqual(scan_exe(p, expected, runner=runner).state, "no-detection")
            args, options = calls[0]
            self.assertEqual(args[0], "/usr/bin/clamscan")
            self.assertEqual(args[-2:], ["--", str(p)])
            self.assertEqual(options["timeout"], 120)
            self.assertIn("--alert-exceeds-max=yes", args)
            self.assertEqual(scan_exe(p, "wrong", runner=runner).state, "error")
            self.assertEqual(len(calls), 1)

    def test_detection_errors_timeout_and_changed_copy_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "reviewed.exe"
            p.write_bytes(b"reviewed fixture")
            expected = identify(p).sha256
            for code, stdout, stderr, state in (
                (1, "Test FOUND", "", "blocked"),
                (2, "", "database unavailable", "error"),
                (0, "", "", "error"),
                (0, str(p) + ": OK", "warning", "error"),
                (0, str(p) + ": OK\nwarning", "", "error"),
            ):
                with self.subTest(code=code, stdout=stdout, stderr=stderr):
                    def runner(args, **kwargs):
                        return subprocess.CompletedProcess(args, code, stdout, stderr)
                    self.assertEqual(scan_exe(p, expected, runner=runner).state, state)
            def missing(*args, **kwargs):
                raise FileNotFoundError("scanner missing")
            def timeout(*args, **kwargs):
                raise subprocess.TimeoutExpired("clamscan", 120)
            self.assertEqual(scan_exe(p, expected, runner=missing).state, "error")
            self.assertEqual(scan_exe(p, expected, runner=timeout).state, "error")
            def modified(args, **kwargs):
                p.write_bytes(b"changed")
                return subprocess.CompletedProcess(args, 0, str(p) + ": OK", "")
            self.assertEqual(scan_exe(p, expected, runner=modified).state, "error")
