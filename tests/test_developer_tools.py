import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from developer_tools import *
class FeatureTests(unittest.TestCase):
    def test_known_commands_only(self):
        finder=lambda n: "/usr/bin/"+n if n in ("git","konsole","kate") else None
        self.assertTrue(availability(finder)["Git"])
        self.assertFalse(availability(finder)["VS Code"])
        self.assertEqual(launch_plan("Git",finder),("/usr/bin/konsole",["--hold","-e","/usr/bin/git","--version"]))
        self.assertEqual(launch_plan("Text editor",finder),("/usr/bin/kate",[]))
        with self.assertRaises(ValueError):launch_plan("sh -c arbitrary",finder)
        with self.assertRaises(FileNotFoundError):launch_plan("VS Code",finder)
