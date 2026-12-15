import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_install_media import inspect_iso
class InstallMediaTests(unittest.TestCase):
    def test_descriptor_structure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"setup.iso"
            raw=bytearray(20*2048)
            offset=16*2048;raw[offset:offset+7]=b"\x00CD001\x01"
            offset=17*2048;raw[offset:offset+7]=b"\x01CD001\x01"
            raw[offset+40:offset+72]=b"TEST_MEDIA".ljust(32,b" ")
            p.write_bytes(raw)
            before=p.read_bytes();media=inspect_iso(p)
            self.assertEqual(media.volume_id,"TEST_MEDIA")
            self.assertEqual(media.size_bytes,len(raw))
            self.assertEqual(p.read_bytes(),before)
            raw[offset+1:offset+6]=b"wrong";p.write_bytes(raw)
            with self.assertRaises(ValueError):inspect_iso(p)
            p.write_bytes(b"invalid")
            with self.assertRaises(ValueError):inspect_iso(p)
            with self.assertRaises(ValueError):inspect_iso(root/"missing.iso")
