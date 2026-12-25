from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ArabicLocalizationConfigTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_locale_generation_includes_english_and_egyptian_arabic(self):
        lines = {line.strip() for line in self.read("config/includes.chroot/etc/locale.gen").splitlines()}
        self.assertIn("en_US.UTF-8 UTF-8", lines)
        self.assertIn("ar_EG.UTF-8 UTF-8", lines)

    def test_keyboard_has_english_and_arabic_with_toggle(self):
        text = self.read("config/includes.chroot/etc/default/keyboard")
        self.assertIn('XKBLAYOUT="us,ara"', text)
        self.assertIn('XKBOPTIONS="grp:alt_shift_toggle"', text)

    def test_locale_defaults_are_predictable_and_arabic_available(self):
        text = self.read("config/includes.chroot/etc/default/locale")
        self.assertIn("LANG=en_US.UTF-8", text)
        self.assertIn("ar_EG", text)

    def test_required_packages_are_declared(self):
        packages = set(self.read("config/package-lists/rawya.list.chroot").split())
        for package in ("locales", "fonts-noto-core", "fonts-noto-extra", "xkb-data", "ibus", "ibus-m17n", "m17n-db"):
            with self.subTest(package=package):
                self.assertIn(package, packages)

if __name__ == "__main__":
    unittest.main()
