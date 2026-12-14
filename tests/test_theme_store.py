import sys,unittest,tempfile
from pathlib import Path
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from theme_store import *
from themes import AURORA
class ThemeStoreTests(unittest.TestCase):
    def test_import_export_and_builtin_protection(self):
        with tempfile.TemporaryDirectory() as d:
            t=replace(AURORA,id="my-theme",name="My Theme")
            p=install_theme(t,d);self.assertEqual(read_theme(p),t)
            self.assertEqual(all_themes(d)[t.id],t)
            with self.assertRaises(FileExistsError):install_theme(replace(t,name='Changed'),d)
            self.assertEqual(read_theme(p),t)
            install_theme(replace(t,name='Changed'),d,replace=True)
            self.assertEqual(read_theme(p).name,'Changed')
            with self.assertRaises(ValueError):install_theme(AURORA,d)
            (Path(d)/"broken.json").write_text("{}")
            self.assertNotIn("broken",all_themes(d))
            p.write_bytes(b"x"*(MAX_BYTES+1))
            with self.assertRaises(ValueError):read_theme(p)
