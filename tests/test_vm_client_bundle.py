import unittest
from pathlib import Path
class VmClientBundle(unittest.TestCase):
    def test_client_bundle(self):
        root=Path(__file__).resolve().parents[1]
        packages=(root/"config/package-lists/rawya.list.chroot").read_text().splitlines()
        self.assertIn("libvirt-clients",packages)
        self.assertIn("virt-viewer",packages)
        self.assertIn("tests/qa_libvirt.py",(root/".github/workflows/triple-review.yml").read_text())
