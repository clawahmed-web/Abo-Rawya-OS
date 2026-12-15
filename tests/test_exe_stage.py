import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_identity import identify
from exe_stage import stage_exe


class StageTests(unittest.TestCase):
    def test_copy_survives_original_replacement_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "fixture.EXE"
            src.write_bytes(b"reviewed")
            expected = identify(src)
            stage, target = stage_exe(src, expected)
            try:
                self.assertEqual(target.name, src.name)
                self.assertNotEqual(target, src)
                self.assertEqual(stat.S_IMODE(target.parent.stat().st_mode), 0o700)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o400)
                self.assertEqual(identify(target).sha256, expected.sha256)
                src.write_bytes(b"replacement")
                self.assertEqual(target.read_bytes(), b"reviewed")
            finally:
                stage.cleanup()
            self.assertFalse(target.exists())
            self.assertEqual(src.read_bytes(), b"replacement")

    def test_reject_modified_and_symlink_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "fixture.exe"
            src.write_bytes(b"reviewed")
            expected = identify(src)
            src.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                stage_exe(src, expected)
            with self.assertRaises(ValueError):
                stage_exe(src, None)
            link = src.with_name("link.exe")
            link.symlink_to(src)
            with self.assertRaises(OSError):
                stage_exe(link, expected)
            wrong = src.with_suffix(".txt")
            os.rename(src, wrong)
            with self.assertRaises(ValueError):
                stage_exe(wrong, identify(wrong))
