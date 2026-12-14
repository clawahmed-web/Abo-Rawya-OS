import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from wine_prefix import prefix_for
class WinePrefixes(unittest.TestCase):
    def test_stable_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"one";b=root/"two";a.mkdir();b.mkdir()
            p=a/"setup.exe";q=b/"setup.exe";p.touch();q.touch()
            self.assertEqual(prefix_for(p,root/"prefix"),prefix_for(p,root/"prefix"))
            self.assertNotEqual(prefix_for(p,root/"prefix"),prefix_for(q,root/"prefix"))
