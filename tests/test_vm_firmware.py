import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_firmware import discover,describe_firmware

class FirmwareTests(unittest.TestCase):
    def test_matching_pair(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ("OVMF_CODE_4M.fd","OVMF_VARS_4M.fd"):
                (root/name).write_bytes(b"fixture")
            self.assertEqual(discover(root).code.name,"OVMF_CODE_4M.fd")
            self.assertIn("not verified",describe_firmware(root))
    def test_mismatched_and_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"OVMF_CODE_4M.fd").write_bytes(b"x")
            (root/"OVMF_VARS.fd").write_bytes(b"x")
            with self.assertRaises(ValueError):discover(root)
            (root/"OVMF_VARS_4M.fd").touch()
            with self.assertRaises(ValueError):discover(root)
