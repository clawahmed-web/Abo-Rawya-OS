import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from install_profiles import CORE,PROFILES,plan,validate_selection


class InstallProfilesTests(unittest.TestCase):
    def test_core_only_and_multi_select(self):
        core=plan([])
        self.assertEqual(set(core["requested"]),CORE)
        self.assertEqual(core["profiles"],())
        selected=plan(["creative","office","cybersecurity"],installed=["clamav","libreoffice"])
        self.assertEqual(selected["profiles"],("office","creative","cybersecurity"))
        self.assertTrue(CORE.issubset(selected["requested"]))
        self.assertIn("blender",selected["missing"])
        self.assertIn("lynis",selected["missing"])
        self.assertEqual(set(selected["already_installed"]),{"clamav","libreoffice"})
        self.assertNotIn("libreoffice",selected["missing"])
        self.assertEqual(len(selected["requested"]),len(set(selected["requested"])))
        self.assertTrue(any("licensed" in x for x in selected["external_requirements"]))

    def test_all_profiles_and_deselection(self):
        all_modes=plan(list(PROFILES))
        for name,profile in PROFILES.items():
            self.assertTrue(set(profile.packages).issubset(all_modes["requested"]),name)
        core=plan([],installed=all_modes["requested"])
        self.assertEqual(set(core["requested"]),CORE)
        self.assertEqual(core["missing"],())
        self.assertNotIn("remove",core)
        self.assertIn("clamav",core["requested"])

    def test_invalid_input(self):
        for value in (None,"gaming",{},["unknown"],["gaming","gaming"],[{}],[1],["; command"]):
            with self.subTest(value=value),self.assertRaises(ValueError):
                validate_selection(value)
