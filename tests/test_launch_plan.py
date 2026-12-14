import sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from launch_plan import plan
class Plans(unittest.TestCase):
    def test_windows_args_are_not_shell(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a; test.EXE";p.write_bytes(b"MZ"+b"0"*16)
            self.assertEqual(plan(p).args,(str(p),))
            p.write_bytes(b"fake")
            with self.assertRaises(ValueError):plan(p)
    def test_jar_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.jar"
            with zipfile.ZipFile(p,"w") as z:z.writestr("META-INF/MANIFEST.MF","Manifest-Version: 1.0\n")
            self.assertEqual(plan(p).args,("-jar",str(p)))
    def test_reject_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.exe";p.write_bytes(b"MZ");l=Path(d)/"b.exe";l.symlink_to(p)
            with self.assertRaises(ValueError):plan(l)
