import sys,tempfile,unittest
from pathlib import Path
from collections import namedtuple
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_readiness import inspect_host,describe
class ReadinessTests(unittest.TestCase):
    def test_real_file_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);dev=p/"kvm";mem=p/"meminfo";mem.write_text("MemTotal: 16777216 kB\n")
            usage=namedtuple("Usage","free")(100*1024**3)
            info=inspect_host(lambda n:"/bin/"+n if n=="virsh" else None,dev,mem,p,lambda *_:True,lambda _:usage)
            self.assertFalse(info.kvm_present);self.assertFalse(info.kvm_access)
            self.assertEqual(info.ram_mib,16384);self.assertEqual(info.free_gib,100)
            dev.touch()
            info=inspect_host(lambda _:None,dev,mem,p,lambda *_:False,lambda _:usage)
            self.assertTrue(info.kvm_present);self.assertFalse(info.kvm_access)
            self.assertIn("KVM: not accessible",describe(info))
            mem.write_text("MemTotal: nonsense kB")
            def fail(_):raise OSError("missing")
            info=inspect_host(lambda _:None,dev,mem,p,lambda *_:True,fail)
            self.assertTrue(info.kvm_access);self.assertIsNone(info.ram_mib);self.assertIsNone(info.free_gib)
