import json
import tempfile
import unittest
from pathlib import Path
from launcher import ASSETS,SOURCE,command,verify_bundle,sha256

class LauncherTests(unittest.TestCase):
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
