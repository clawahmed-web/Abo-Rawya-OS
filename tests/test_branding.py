import json
import pathlib
import shlex
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1] / "config/includes.chroot"

class BrandingTests(unittest.TestCase):
    def test_release_identity(self):
        fields = dict(line.split("=", 1) for line in (ROOT / "usr/share/abo-rawya/os-release").read_text().splitlines())
        self.assertEqual(fields["ID"], "abo-rawya")
        self.assertEqual(fields["ID_LIKE"], "debian")
        self.assertEqual(shlex.split(fields["NAME"]), ["Abo Rawya OS"])
        self.assertIn("Development", fields["PRETTY_NAME"])
    def test_logo_svg(self):
        logo = ET.parse(ROOT / "usr/share/pixmaps/abo-rawya.svg").getroot()
        self.assertEqual(logo.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(logo.attrib["viewBox"], "0 0 128 128")
    def test_wallpaper_package(self):
        folder = ROOT / "usr/share/wallpapers/AboRawyaAurora"
        meta = json.loads((folder / "metadata.json").read_text())
        self.assertEqual(meta["KPlugin"]["Id"], folder.name)
        svg = ET.parse(folder / "contents/images/1920x1080.svg").getroot()
        self.assertEqual((svg.attrib["width"], svg.attrib["height"]), ("1920", "1080"))

if __name__ == "__main__":
    unittest.main()
