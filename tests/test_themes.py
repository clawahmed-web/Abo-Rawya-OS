import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from themes import Theme,AURORA,PRESETS,get_theme
class ThemeTests(unittest.TestCase):
    def test_round_trip(self):
        for theme in PRESETS.values():
            self.assertEqual(Theme.from_dict(theme.to_dict()),theme)
            self.assertIn(theme.accent,theme.stylesheet())
    def test_invalid_fields(self):
        for field,value in (("id","../bad"),("background","red;"),("radius",True),("radius",31),("motion","yes"),("layout","unknown"),("dock","top"),("name","")):
            data=AURORA.to_dict();data[field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):Theme.from_dict(data)
    def test_unknown_fields_and_id(self):
        for data in ({},dict(AURORA.to_dict(),arbitrary="x")):
            with self.assertRaises(ValueError):Theme.from_dict(data)
        with self.assertRaises(ValueError):get_theme("missing")
    def test_distinct_presets(self):
        self.assertEqual(len({t.layout for t in PRESETS.values()}),3)
        self.assertEqual(len({t.stylesheet() for t in PRESETS.values()}),3)
