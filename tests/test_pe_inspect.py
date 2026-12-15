import struct
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from pe_inspect import inspect_pe


def fixture(machine=0x8664, magic=0x20b, flags=2, subsystem=3):
    dos = bytearray(64)
    dos[:2] = b"MZ"
    struct.pack_into("<I", dos, 60, 64)
    opt = bytearray(112 if magic == 0x20b else 96)
    struct.pack_into("<H", opt, 0, magic)
    struct.pack_into("<H", opt, 68, subsystem)
    return dos + b"PE\0\0" + struct.pack("<HHIIIHH", machine, 1, 0, 0, 0, len(opt), flags) + opt + bytes(40)


class PEInspection(unittest.TestCase):
    def test_architectures_and_kind(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fixture.exe"
            for machine, magic, arch, bits in ((0x14c, 0x10b, "x86", 32), (0x8664, 0x20b, "x86_64", 64), (0xaa64, 0x20b, "arm64", 64)):
                p.write_bytes(fixture(machine, magic))
                info = inspect_pe(p)
                self.assertEqual((info.architecture, info.bits, info.kind), (arch, bits, "application"))
            p.write_bytes(fixture(flags=0x2002))
            self.assertEqual(inspect_pe(p).kind, "library")
            p.write_bytes(fixture(subsystem=1))
            self.assertEqual(inspect_pe(p).kind, "driver-or-native")

    def test_reject_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fixture.exe"
            for data in (b"no", fixture()[:-1], fixture(0x14c, 0x20b), fixture(0xffff), fixture(flags=0)):
                p.write_bytes(data)
                with self.assertRaises(ValueError):
                    inspect_pe(p)
            p.write_bytes(fixture())
            link = p.with_name("link.exe")
            link.symlink_to(p)
            with self.assertRaises(OSError):
                inspect_pe(link)
            folder = p.with_name("folder.exe")
            folder.mkdir()
            with self.assertRaises(ValueError):
                inspect_pe(folder)
