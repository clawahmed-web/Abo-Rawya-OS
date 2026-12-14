from pathlib import Path
import unittest
class BuildPolicy(unittest.TestCase):
    def test_checkpoint_trigger(self):
        root=Path(__file__).resolve().parents[1]
        text=(root/".github/workflows/build-iso.yml").read_text()
        self.assertIn("release/iso-build-request.txt",text)
        self.assertNotIn("'config/**'",text)
        self.assertIn("workflow_dispatch:",text)
        self.assertTrue((root/"release/iso-build-request.txt").is_file())
