import sys,unittest
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_create import define_new
class CreateTests(unittest.TestCase):
    def test_define(self):
        calls=[]; key=[]
        def run(uri,args):
            calls.append(args[0])
            if args[0]=="list":return ""
            if args[0]=="define":
                key.append(ET.parse(args[-1]).getroot().findtext("uuid"))
                return ""
            return key[0]
        self.assertEqual(define_new("qemu:///session","<domain><name>fixture</name></domain>",run),key[0])
        self.assertEqual(calls,["list","define","domuuid"])
    def test_existing(self):
        def run(uri,args):
            self.assertEqual(args[0],"list")
            return "fixture\n"
        with self.assertRaises(ValueError):define_new("qemu:///session","<domain><name>fixture</name></domain>",run)
