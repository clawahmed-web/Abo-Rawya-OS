import unittest
from pathlib import Path
class ProvenanceTests(unittest.TestCase):
    def test_iso_evidence_contract(self):
        root=Path(__file__).resolve().parents[1]
        workflow=(root/".github/workflows/build-iso.yml").read_text()
        for name in ("source-commit.txt","requested-packages.txt","SHA256SUMS","$GITHUB_SHA"):
            self.assertIn(name,workflow)
        self.assertIn("Checkpoint 108",(root/"release/iso-build-request.txt").read_text())
