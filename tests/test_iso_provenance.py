import re
import unittest
from pathlib import Path


def checkpoint_number(text):
    match = re.match(r"^Checkpoint ([1-9][0-9]*)\s+—\s+\S", text)
    if not match:
        raise ValueError("Invalid checkpoint request")
    number = int(match.group(1))
    if not 1 <= number <= 800:
        raise ValueError("Checkpoint outside current roadmap")
    return number


class ProvenanceTests(unittest.TestCase):
    def test_iso_evidence_contract(self):
        root=Path(__file__).resolve().parents[1]
        workflow=(root/".github/workflows/build-iso.yml").read_text()
        for name in ("source-commit.txt","requested-packages.txt","SHA256SUMS","$GITHUB_SHA","live-payload.json","checkpoint_manifest.py"):
            self.assertIn(name,workflow)
        checkpoint_number((root/"release/iso-build-request.txt").read_text())

    def test_checkpoint_request_versions(self):
        for number in (108,150,158,800):
            self.assertEqual(checkpoint_number(f"Checkpoint {number} — build request"),number)
        for text in ("Checkpoint 0 — build", "Checkpoint 801 — build", "Checkpoint 1500 — build", "Checkpoint 0150 — build", "random Checkpoint 150 — build", "Checkpoint 150"):
            with self.subTest(text=text),self.assertRaises(ValueError):
                checkpoint_number(text)
