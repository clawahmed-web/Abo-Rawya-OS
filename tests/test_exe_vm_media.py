import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_identity import identify
from exe_vm_media import export_media
from test_pe_inspect import fixture


class TransferTests(unittest.TestCase):
    def test_scan_denial_invalid_and_existing_output(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source.exe"
            source.write_bytes(fixture())
            expected = identify(source)
            destination = root / "transfer.iso"
            def forbidden(*args, **kwargs):
                self.fail("External tool must not run")
            def deny(*args):
                raise ValueError("Detection")
            with self.assertRaises(ValueError):
                export_media(source, expected, destination, scanner=deny, runner=forbidden)
            self.assertFalse(destination.exists())
            destination.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                export_media(source, expected, destination, scanner=forbidden, runner=forbidden)
            self.assertEqual(destination.read_bytes(), b"keep")
            destination.unlink()
            source.write_bytes(b"MZ")
            with self.assertRaises(ValueError):
                export_media(source, identify(source), destination, scanner=forbidden, runner=forbidden)
            self.assertFalse(destination.exists())

    def test_failed_builder_does_not_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source.exe"
            source.write_bytes(fixture())
            dest = root / "transfer.iso"
            def fail(args, **kwargs):
                return subprocess.CompletedProcess(args, 1, "", "fixture error")
            with self.assertRaises(ValueError):
                export_media(source, identify(source), dest, scanner=lambda *args: None, runner=fail)
            self.assertFalse(dest.exists())
            self.assertEqual(list(root.iterdir()), [source])
