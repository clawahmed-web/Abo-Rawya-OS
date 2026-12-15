import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_disk import create_disk,GIB
class VmDiskTests(unittest.TestCase):
    def test_rejections_before_execution(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);existing=root/"old.qcow2";existing.write_bytes(b"preserve")
            def no_run(*a,**k):self.fail("Must not execute")
            free=lambda _:SimpleNamespace(free=200*GIB)
            for target,size in ((existing,64),(root/"bad.raw",64),(root/"bad.qcow2",1)):
                with self.assertRaises((ValueError,FileExistsError)):create_disk(target,size,runner=no_run,disk_usage=free)
            link=root/"link.qcow2";link.symlink_to(root/"missing")
            with self.assertRaises(FileExistsError):create_disk(link,64,runner=no_run,disk_usage=free)
            with self.assertRaises(ValueError):create_disk(root/"new.qcow2",64,runner=no_run,disk_usage=lambda _:SimpleNamespace(free=95*GIB))
            self.assertEqual(existing.read_bytes(),b"preserve")
            self.assertFalse((root/"new.qcow2").exists())
