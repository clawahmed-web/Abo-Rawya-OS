import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_identity import identify, require_same


class IdentityTests(unittest.TestCase):
    def test_modified_and_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sample.exe"
            p.write_bytes(b"first")
            original = identify(p)
            self.assertEqual(original.sha256, hashlib.sha256(b"first").hexdigest())
            require_same(p, original)
            p.write_bytes(b"other")
            with self.assertRaises(ValueError):
                require_same(p, original)
            original = identify(p)
            q = p.with_name("replacement")
            q.write_bytes(b"other")
            os.replace(q, p)
            with self.assertRaises(ValueError):
                require_same(p, original)

    def test_file_guards(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "sample.exe"
            p.write_bytes(b"abc")
            with self.assertRaises(ValueError):
                identify(p, limit=2)
            with self.assertRaises(ValueError):
                require_same(p, None)
            link = root / "link.exe"
            link.symlink_to(p)
            with self.assertRaises(OSError):
                identify(link)
            with self.assertRaises(ValueError):
                identify(root)
            fifo = root / "pipe.exe"
            os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                identify(fifo)
            p.write_bytes(b"")
            with self.assertRaises(ValueError):
                identify(p)
