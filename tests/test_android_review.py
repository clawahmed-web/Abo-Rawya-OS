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
    def test_xapk_review_no_extraction(self):
        from android_review import review_xapk,describe_xapk
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bundle.xapk"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("base.apk",b"fixture")
                z.writestr("split_config.apk",b"fixture")
                z.writestr("Android/obb/game/main.obb",b"fixture")
            r=review_xapk(p)
            self.assertEqual(len(r.apks),2);self.assertEqual(len(r.obbs),1)
            self.assertIn("No extraction",describe_xapk(r))
            self.assertEqual(list(Path(d).iterdir()),[p])
            with zipfile.ZipFile(p,"w") as z:z.writestr("data.obb",b"x")
            with self.assertRaises(ValueError):review_xapk(p)
    def test_single_export_and_refusals(self):
        from android_review import export_single_apk
        from io import BytesIO
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"bundle.xapk";target=root/"output.apk"
            payload=BytesIO()
            with zipfile.ZipFile(payload,"w") as z:z.writestr("AndroidManifest.xml",b"fixture")
            with zipfile.ZipFile(p,"w") as z:z.writestr("nested/base.apk",payload.getvalue())
            self.assertEqual(export_single_apk(p,target),target)
            self.assertEqual(target.read_bytes(),payload.getvalue())
            with self.assertRaises(FileExistsError):export_single_apk(p,target)
            target.unlink()
            with zipfile.ZipFile(p,"a") as z:z.writestr("data.obb",b"fixture")
            with self.assertRaises(ValueError):export_single_apk(p,target)
            self.assertFalse(target.exists())
            with zipfile.ZipFile(p,"w") as z:z.writestr("base.apk",b"invalid")
            with self.assertRaises(ValueError):export_single_apk(p,target)
            self.assertFalse(target.exists())
