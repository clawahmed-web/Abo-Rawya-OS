import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from signature_motion import *
from mascot_catalog import SPECIES
class SignatureTests(unittest.TestCase):
    def test_distinct_profiles_and_reduced_motion(self):
        self.assertEqual(set(PROFILES),set(SPECIES))
        poses=set()
        for species,profile in PROFILES.items():
            self.assertEqual(sample(species,0),Pose())
            self.assertEqual(sample(species,profile.duration),Pose())
            self.assertEqual(sample(species,profile.duration*.35,True),Pose())
            poses.add(sample(species,profile.duration*.35))
        self.assertEqual(len(poses),len(SPECIES))
        self.assertEqual(sample("unknown",1),Pose())
        self.assertEqual(sample("wolf",float("nan")),Pose())
