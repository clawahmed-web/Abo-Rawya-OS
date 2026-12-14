import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from runtime import classify
class RuntimeTests(unittest.TestCase):
    def test_formats(self):
        for name,first in (("a.EXE","wine"),("a.msi","wine-msiexec"),("a.apk","waydroid"),("a.rpm","unsupported-native"),("a.jar","java")):
            self.assertEqual(classify(name).candidates[0],first)
    def test_unknown(self):
        self.assertEqual(classify("a.exe.txt").candidates,())
