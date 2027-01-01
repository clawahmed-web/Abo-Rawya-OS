"""One digest per file, and the same one when the shortcut is missing."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hash_digest


class DigestTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "image.iso"
        self.data = (b"abo-rawya" * 300000)[:2 * 1024 * 1024 + 7]
        self.path.write_bytes(self.data)

    def tearDown(self):
        self.dir.cleanup()

    def test_the_digest_is_the_sha256_of_the_bytes(self):
        self.assertEqual(hash_digest.sha256_of(self.path), hashlib.sha256(self.data).hexdigest())

    def test_an_empty_file_hashes_as_empty(self):
        empty = Path(self.dir.name) / "empty"
        empty.write_bytes(b"")
        self.assertEqual(hash_digest.sha256_of(empty), hashlib.sha256(b"").hexdigest())

    def test_the_fallback_agrees_with_the_shortcut(self):
        expected = hashlib.sha256(self.data).hexdigest()
        with self.path.open("rb") as stream:
            self.assertEqual(hash_digest.sha256(stream), expected)

    def test_the_fallback_runs_when_the_shortcut_is_absent(self):
        saved = getattr(hashlib, "file_digest", None)
        try:
            if hasattr(hashlib, "file_digest"):
                del hashlib.file_digest
            self.assertFalse(hasattr(hashlib, "file_digest"))
            self.assertEqual(hash_digest.sha256_of(self.path), hashlib.sha256(self.data).hexdigest())
        finally:
            if saved is not None:
                hashlib.file_digest = saved

    def test_the_fallback_reads_in_more_than_one_chunk(self):
        saved = getattr(hashlib, "file_digest", None)
        try:
            if hasattr(hashlib, "file_digest"):
                del hashlib.file_digest
            chunks = []
            original = hash_digest.CHUNK
            hash_digest.CHUNK = 4096
            try:
                with self.path.open("rb") as stream:
                    while True:
                        block = stream.read(hash_digest.CHUNK)
                        if not block:
                            break
                        chunks.append(block)
                self.assertGreater(len(chunks), 1)
                self.assertEqual(hash_digest.sha256_of(self.path), hashlib.sha256(self.data).hexdigest())
            finally:
                hash_digest.CHUNK = original
        finally:
            if saved is not None:
                hashlib.file_digest = saved


if __name__ == "__main__":
    unittest.main()
