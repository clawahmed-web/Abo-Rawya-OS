import unittest
from pathlib import Path
class BundleTests(unittest.TestCase):
    def test_verifier_is_bundled(self):
        root=Path(__file__).resolve().parents[1]
        self.assertIn("apksigner",(root/"config/package-lists/rawya.list.chroot").read_text().splitlines())
        self.assertIn("tests/qa_apk_signature.py",(root/".github/workflows/triple-review.yml").read_text())
