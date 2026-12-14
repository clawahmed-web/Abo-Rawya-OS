import sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from android_review import review_apk,describe_apk
class AndroidReviewTests(unittest.TestCase):
    def test_structure_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.apk"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("AndroidManifest.xml",b"fixture")
                z.writestr("classes.dex",b"fixture")
                z.writestr("lib/arm64-v8a/example.so",b"fixture")
            r=review_apk(p)
            self.assertEqual((r.entries,r.dex,r.architectures),(3,1,("arm64-v8a",)))
            self.assertIn("signature not verified",describe_apk(r))
            with zipfile.ZipFile(p,"w") as z:z.writestr("../escape",b"x")
            with self.assertRaises(ValueError):review_apk(p)
            with zipfile.ZipFile(p,"w") as z:z.writestr("classes.dex",b"x")
            with self.assertRaises(ValueError):review_apk(p)
