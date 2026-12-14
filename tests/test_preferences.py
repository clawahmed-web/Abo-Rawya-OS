import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from preferences import load,save,DEFAULTS,validate
class PreferenceTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"settings.json"; self.assertEqual(load(p),DEFAULTS)
            save({"mascot_size":120,"reduced_motion":True},p)
            self.assertEqual(load(p)["mascot_size"],120);self.assertTrue(load(p)["reduced_motion"])
            p.write_text("bad json");self.assertEqual(load(p),DEFAULTS)
    def test_invalid(self):
        self.assertEqual(validate({"mascot_size":999,"mascot_speed":float("nan"),"theme":"../x","reduced_motion":"yes"}),DEFAULTS)
