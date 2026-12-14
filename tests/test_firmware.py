import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from firmware_boot import iso_path, qmp, command


class FirmwareTests(unittest.TestCase):
    def test_valid_and_invalid_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "test.iso"
            image.write_bytes(b"fixture")
            (root / "SHA256SUMS").write_text(hashlib.sha256(b"fixture").hexdigest() + "  test.iso\n")
            self.assertEqual(iso_path(root), image.resolve())
            image.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                iso_path(root)

    def test_qmp_events_and_reply(self):
        class Stream:
            def __init__(self):
                self.input = io.BytesIO(b'{"event":"RESUME"}\n{"return":{"running":true}}\n')
                self.output = io.BytesIO()
            def write(self, value):
                self.output.write(value)
            def flush(self):
                pass
            def readline(self):
                return self.input.readline()
        stream = Stream()
        self.assertTrue(qmp(stream, "query-status")["running"])
        self.assertIn(b"query-status", stream.output.getvalue())

    def test_bios_uses_iso_not_direct_kernel(self):
        cmd = command(Path("/fixture.iso"), "bios", Path("/tmp"))
        self.assertIn("-cdrom", cmd)
        self.assertNotIn("-kernel", cmd)
        self.assertNotIn("-initrd", cmd)


if __name__ == "__main__":
    unittest.main()
