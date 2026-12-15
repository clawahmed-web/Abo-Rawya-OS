import unittest
from pathlib import Path
class EngineBundle(unittest.TestCase):
    def test_engine_recipe_and_fixture(self):
        root=Path(__file__).resolve().parents[1]
        packages=(root/"config/package-lists/rawya.list.chroot").read_text().splitlines()
        for name in ("qemu-system-x86","qemu-utils","libvirt-daemon-system","libvirt-daemon-driver-qemu","ovmf"):
            self.assertIn(name,packages)
        self.assertIn("tests/qa_qemu_engine.py",(root/".github/workflows/triple-review.yml").read_text())
