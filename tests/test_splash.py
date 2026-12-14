import pathlib
import unittest
import configparser
import xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[1]
THEME = ROOT / "config/includes.chroot/usr/share/plymouth/themes/rawya"
class SplashTests(unittest.TestCase):
    def test_theme_paths(self):
        cfg = configparser.ConfigParser()
        cfg.read(THEME / "rawya.plymouth")
        self.assertEqual(cfg["Plymouth Theme"]["ModuleName"], "script")
        self.assertEqual(cfg["script"]["ScriptFile"], "/usr/share/plymouth/themes/rawya/rawya.script")
    def test_animation_assets(self):
        code = (THEME / "rawya.script").read_text()
        hook = (ROOT / "config/hooks/live/0910-rawya-splash.hook.chroot").read_text()
        for name in ("logo", "wordmark", "dot"):
            self.assertIn(f'Image("{name}.png")', code)
            self.assertIn(f'{name}.png', hook)
        self.assertIn("Plymouth.SetRefreshFunction", code)
        for file in ("wordmark.svg", "dot.svg"):
            self.assertEqual(ET.parse(THEME / file).getroot().tag, "{http://www.w3.org/2000/svg}svg")
    def test_build_integration(self):
        packages = (ROOT / "config/package-lists/rawya.list.chroot").read_text().splitlines()
        for pkg in ("plymouth", "plymouth-themes", "librsvg2-bin", "fonts-dejavu-core"):
            self.assertIn(pkg, packages)
        self.assertIn("quiet splash", (ROOT / "scripts/build.sh").read_text())
if __name__ == "__main__":
    unittest.main()
