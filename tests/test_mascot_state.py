import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from mascot_state import MascotState
class MascotTests(unittest.TestCase):
    def test_bounce(self):
        state=MascotState(x=89,y=20,vx=100)
        state.step(.1,100,100,10)
        self.assertEqual(state.x,90); self.assertLess(state.vx,0)
    def test_pause_and_motion(self):
        state=MascotState(paused=True)
        self.assertEqual(state.step(.1,100,100,10),(20,20))
        state.paused=False; state.reduced_motion=True
        self.assertEqual(state.step(.1,100,100,10),(20,20))
    def test_small_screen(self):
        state=MascotState()
        self.assertEqual(state.step(.1,4,4,10),(0,0))
    def test_mood_validation(self):
        state=MascotState(); state.set_mood("reading")
        self.assertEqual(state.mood,"reading")
        state.set_mood("eating");self.assertEqual(state.mood,"eating")
        with self.assertRaises(ValueError): state.set_mood("unknown")
    def test_invalid_geometry(self):
        with self.assertRaises(ValueError): MascotState().step(float("nan"),100,100,10)
