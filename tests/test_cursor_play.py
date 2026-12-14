import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from cursor_play import CursorPlay
class PlayTests(unittest.TestCase):
    def test_flee_hide_chase_grab(self):
        p=CursorPlay();x,y=200,200
        x,y,active=p.step(.1,x,y,260,240,800,600,96,True,True,(100,100))
        self.assertTrue(active);self.assertLess(x,200);self.assertEqual(p.mode,"flee")
        for _ in range(50):x,y,_=p.step(.1,x,y,260,240,800,600,96,False,True,(100,100))
        self.assertEqual(p.mode,"idle")
        for _ in range(21):x,y,_=p.step(.1,x,y,260,240,800,600,96,False,True)
        x,y,_=p.step(.1,x,y,500,400,800,600,96,True,True)
        self.assertEqual(p.mode,"chase")
        self.assertGreater(x,100)
        x,y,_=p.step(.1,x,y,x+48,y+48,800,600,96,True,True)
        self.assertEqual(p.mode,"grab")
        for _ in range(8):x,y,_=p.step(.1,x,y,0,0,800,600,96,False,True)
        self.assertEqual(p.mode,"idle")
    def test_disabled_and_bounds(self):
        p=CursorPlay()
        x,y,_=p.step(.1,0,0,500,500,100,100,96,True,True)
        self.assertTrue(0<=x<=4 and 0<=y<=4)
        self.assertFalse(p.step(.1,x,y,0,0,100,100,96,True,False)[2])
        self.assertEqual(p.mode,"idle")
        with self.assertRaises(ValueError):p.step(float("nan"),0,0,0,0,100,100,96,True,True)
