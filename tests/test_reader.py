import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from reader import read_document,MAX_BYTES,preview
class ReaderTests(unittest.TestCase):
    def test_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.txt"; p.write_text("مرحبا Abshdy",encoding="utf-8")
            self.assertEqual(read_document(p),"مرحبا Abshdy")
    def test_limits(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.txt"; p.write_bytes(b"x"*(MAX_BYTES+1))
            with self.assertRaises(ValueError): read_document(p)
            p.write_bytes(b"binary\x00")
            with self.assertRaises(ValueError): read_document(p)
            with self.assertRaises(ValueError): read_document(Path(d)/"a.exe")
    def test_preview(self): self.assertEqual(preview("abcd",3),"abc…")
