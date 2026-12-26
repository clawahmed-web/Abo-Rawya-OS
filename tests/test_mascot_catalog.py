import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from mascot_catalog import MascotSelection,selections,SPECIES,FORMS,SHARED_ACTIONS
from preferences import save,load,DEFAULTS,validate
class CatalogTests(unittest.TestCase):
    def test_every_catalog_choice_shares_actions(self):
        choices=selections()
        total=len(SPECIES)*len(FORMS)
        self.assertEqual(len(choices),total)
        self.assertEqual(len(set(choices)),total)
        self.assertEqual({c.species for c in choices},set(SPECIES))
        self.assertEqual({c.form for c in choices},set(FORMS))
        for choice in choices:
            self.assertEqual(choice.intended_actions,SHARED_ACTIONS)
            self.assertTrue(choice.character.arabic)
            self.assertTrue(choice.appearance.arabic)
    def test_invalid_choices(self):
        for species,form in (("unknown","normal"),("wolf","missing"),([],"normal"),("wolf",{})):
            with self.assertRaises(ValueError):MascotSelection(species,form)
    def test_persistence_and_backward_compatibility(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"prefs.json"
            for choice in selections():
                save(dict(mascot_species=choice.species,mascot_form=choice.form),path)
                p=load(path)
                self.assertEqual(MascotSelection(p["mascot_species"],p["mascot_form"]),choice)
            path.write_text('{"mascot_size":120}')
            p=load(path)
            self.assertEqual(p["mascot_species"],DEFAULTS["mascot_species"])
            self.assertEqual(p["mascot_form"],DEFAULTS["mascot_form"])
            self.assertEqual(p["mascot_size"],120)
    def test_invalid_config_falls_back(self):
        self.assertEqual(validate({"mascot_species":[],"mascot_form":"bad"}),DEFAULTS)
