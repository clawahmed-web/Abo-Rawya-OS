import json
import tempfile
import unittest
from pathlib import Path
from boot_readiness import desktop_ready
from launcher import ASSETS,SOURCE,command,verify_bundle,sha256

class LauncherTests(unittest.TestCase):
    def test_desktop_readiness(self):
        # Exact observed Candidate 7 guest journal line.
        self.assertTrue(desktop_ready(b"[  118.617998] rawya-gui-probe[1034]: RAWYA_GUI_READY session=1 type=wayland\r\n"))
        self.assertTrue(desktop_ready(b"RAWYA_GUI_READY session=2 type=x11\n"))
        self.assertFalse(desktop_ready(b"kernel command line: RAWYA_GUI_READY session=1 type=wayland\n"))
        self.assertFalse(desktop_ready(b"[  118.617998] other-service[1034]: RAWYA_GUI_READY session=1 type=wayland\n"))
        self.assertFalse(desktop_ready(b"RAWYA_GUI_READY session=1 type=invalid\n"))
        self.assertFalse(desktop_ready(b"debian login:"))
    def test_modes_and_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            engine=root/"qemu/bin/qemu-system-x86_64.exe"
            engine.parent.mkdir(parents=True);engine.touch()
            for name in ASSETS:(root/name).write_text(name)
            manifest={"source_commit":SOURCE,"sha256":{name:sha256(root/name) for name in ASSETS}}
            (root/"vm-assets.json").write_text(json.dumps(manifest))
            verify_bundle(root)
            temp=command(root,4096,2)
            self.assertIn("-snapshot",temp)
            self.assertNotIn("-drive",temp)
            self.assertIn("none",temp)
            disk=root/"rawya-150-persistence.qcow2";disk.touch()
            persistent=command(root,6144,4,disk)
            self.assertIn("persistence",persistent[-1])
            self.assertNotIn("-snapshot",persistent)
            self.assertIn("-drive",persistent)
            with self.assertRaises(ValueError):command(root,1,2)
            with self.assertRaises(ValueError):command(root,4096,2,root/"rawya.iso")
            (root/"rawya.iso").write_text("tampered")
            with self.assertRaises(ValueError):verify_bundle(root)
if __name__=="__main__":unittest.main()
