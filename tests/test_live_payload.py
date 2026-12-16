import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from verify_live_payload import installed_packages,requested_packages,verify,CRITICAL


class LivePayloadTests(unittest.TestCase):
    def test_status_and_package_list(self):
        self.assertEqual(installed_packages("Package: nemo\nStatus: install ok installed\nDescription: test\n more\n\nPackage: dolphin\nStatus: deinstall ok config-files\n"),{"nemo"})
        self.assertEqual(requested_packages("nemo\n# comment\nxdg-utils # comment\n"),{"nemo","xdg-utils"})
        for text in ("","$(cmd)","nemo=1"):
            with self.assertRaises(ValueError):requested_packages(text)

    def test_exact_content_and_missing_packages(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package_list=root/"config/package-lists/rawya.list.chroot"
            package_list.parent.mkdir(parents=True);package_list.write_text("nemo\ndolphin\n")
            data={"var/lib/dpkg/status":b"Package: nemo\nStatus: install ok installed\n\nPackage: dolphin\nStatus: install ok installed\n"}
            for name in CRITICAL:
                target=root/"config/includes.chroot"/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(name.encode());data[name]=target.read_bytes()
            self.assertEqual(verify(root,data.__getitem__)["requested_installed"],["dolphin","nemo"])
            data[CRITICAL[0]]=b"stale"
            with self.assertRaisesRegex(ValueError,"differs from source"):verify(root,data.__getitem__)
            data["var/lib/dpkg/status"]=b"Package: nemo\nStatus: install ok installed\n"
            with self.assertRaisesRegex(ValueError,"Missing installed packages: dolphin"):verify(root,data.__getitem__)
