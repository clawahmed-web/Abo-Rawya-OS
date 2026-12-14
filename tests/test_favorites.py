import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from favorites import validate_favorites,DEFAULT_FAVORITES
from preferences import validate
class FavoritesTests(unittest.TestCase):
    def test_validation(self):
        self.assertEqual(validate_favorites(None),list(DEFAULT_FAVORITES))
        self.assertEqual(validate_favorites(["Files","Files",None,"unknown"],{"Files"}),["Files"])
        self.assertEqual(validate_favorites(list("abcdefgh")),list("abcdef"))
        self.assertEqual(validate({"favorites":[]})["favorites"],[])
