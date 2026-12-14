import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from runtime_probe import inspect
class ProbeTests(unittest.TestCase):
    def test_detect_tools_without_launch(self):
        info=inspect("test.EXE",lambda tool:"/usr/bin/wine" if tool=="wine" else None)
        self.assertEqual(info["kind"],"Windows")
        self.assertEqual([x["available"] for x in info["candidates"]],[True,False])
    def test_unsupported(self):
        self.assertEqual(inspect("a.rpm",lambda _: "/bin/true")["candidates"][0]["available"],False)
