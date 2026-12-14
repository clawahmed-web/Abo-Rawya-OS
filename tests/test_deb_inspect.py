import sys,tempfile,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from deb_inspect import inspect_deb
class DebTests(unittest.TestCase):
    def test_review_real_package(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"pkg";(root/"DEBIAN").mkdir(parents=True)
            (root/"DEBIAN/control").write_text("Package: rawya-test\nVersion: 1.0\nArchitecture: all\nMaintainer: Test <test@example.invalid>\nDescription: Fixture\n")
            p=Path(d)/"test.deb"
            subprocess.run(["dpkg-deb","--build",str(root),str(p)],check=True,capture_output=True)
            text=inspect_deb(p)
            self.assertIn("rawya-test",text);self.assertIn("1.0",text)
            p.write_bytes(b"invalid")
            with self.assertRaises(ValueError):inspect_deb(p)
