import sys,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_definition import build_xml
from vm_resources import Plan
from vm_firmware import Firmware

class DefinitionTests(unittest.TestCase):
    def test_definition(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            disk=p/"a&b.qcow2";iso=p/"install.iso"
            disk.touch();iso.touch()
            fw=Firmware(p/"code.fd",p/"vars.fd")
            root=ET.fromstring(build_xml("Rawya-Windows",Plan(4096,2,64),disk,iso,fw))
            self.assertEqual(root.find("os/loader").get("secure"),"yes")
            self.assertEqual(root.find("devices/tpm/backend").get("version"),"2.0")
            self.assertEqual(root.find("devices/disk/source").get("file"),str(disk))
            self.assertIsNotNone(root.find("devices/disk[@device='cdrom']/readonly"))
            self.assertEqual(root.find("devices/graphics").get("listen"),"127.0.0.1")
            nic=root.find("devices/interface")
            self.assertIsNotNone(nic)
            self.assertEqual(nic.get("type"),"network")
            self.assertEqual(nic.find("source").get("network"),"default")
            self.assertEqual(nic.find("model").get("type"),"e1000e")
            self.assertEqual(nic.find("link").get("state"),"up")
            self.assertEqual(len(root.findall("devices/interface")),1)
            with self.assertRaises(ValueError):build_xml("../bad",Plan(4096,2,64),disk,iso,fw)
            with self.assertRaises(ValueError):build_xml("valid",Plan(1024,2,64),disk,iso,fw)
            with self.assertRaises(ValueError):build_xml("valid",Plan(4096,2,64),disk,disk,fw)
