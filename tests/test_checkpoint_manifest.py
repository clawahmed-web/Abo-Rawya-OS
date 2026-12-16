import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from checkpoint_manifest import inspect

SHA="1"*40


class ManifestTests(unittest.TestCase):
    def fixture(self,root):
        iso=root/"rawya.iso";iso.write_bytes(b"synthetic iso fixture")
        (root/"SHA256SUMS").write_text(hashlib.sha256(iso.read_bytes()).hexdigest()+"  rawya.iso\n")
        (root/"source-commit.txt").write_text(SHA+"\n")
        (root/"live-payload.json").write_text(json.dumps({"verified_files":{"test":"digest"},"requested_installed":["nemo"]}))
        (root/"requested-packages.txt").write_text("nemo\n")
        (root/"live-files.txt").write_text("filesystem.squashfs\n")
        return iso

    def test_manifest_and_mismatches(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);iso=self.fixture(root)
            result=inspect(root,SHA)
            self.assertEqual(result["source_commit"],SHA)
            self.assertEqual(result["status"],"build-verified-only")
            self.assertEqual(result["files"]["rawya.iso"]["bytes"],iso.stat().st_size)
            with self.assertRaisesRegex(ValueError,"commit mismatch"):inspect(root,"2"*40)
            iso.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError,"checksum mismatch"):inspect(root,SHA)

    def test_missing_and_duplicate_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            (root/"other.iso").touch()
            with self.assertRaisesRegex(ValueError,"exactly one"):inspect(root,SHA)
            (root/"other.iso").unlink()
            (root/"live-payload.json").unlink()
            with self.assertRaisesRegex(ValueError,"Missing"):inspect(root,SHA)
