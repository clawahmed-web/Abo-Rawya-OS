import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from nutrition import Nutrition
class NutritionTests(unittest.TestCase):
    def test_feed_and_refill(self):
        n=Nutrition();self.assertTrue(n.feed());self.assertEqual((n.fullness,n.basket),(82,3))
        self.assertTrue(n.feed());self.assertEqual(n.fullness,100)
        self.assertFalse(n.feed());self.assertEqual(n.basket,2)
        n.refill();self.assertEqual(n.basket,4)
    def test_hunger_bounds(self):
        n=Nutrition(1,0);n.advance(60);self.assertEqual(n.fullness,0)
        self.assertEqual(n.label,"Hungry");self.assertFalse(n.feed())
        with self.assertRaises(ValueError):n.advance(-1)
