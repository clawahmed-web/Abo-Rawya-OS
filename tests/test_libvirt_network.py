import sys,subprocess,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from libvirt_network import inspect_default_network,start_default_nat

class LibvirtNetworkTests(unittest.TestCase):
    def setup_runner(self, active=False, mode="nat", start_rc=0):
        calls=[]
        def runner(args,**kwargs):
            calls.append(args)
            if "net-info" in args:
                return subprocess.CompletedProcess(args,0,"Name: default\nActive: "+("yes" if active else "no")+"\n","")
            if "net-dumpxml" in args:
                return subprocess.CompletedProcess(args,0,f"<network><name>default</name><forward mode='{mode}'/><bridge name='virbr0'/></network>","")
            if "net-start" in args:
                return subprocess.CompletedProcess(args,start_rc,"","failure" if start_rc else "")
            raise AssertionError(args)
        return calls,runner
    def test_inspection_is_read_only_and_reports_inactive_nat(self):
        calls,runner=self.setup_runner()
        state=inspect_default_network(finder=lambda n:"/usr/bin/virsh",runner=runner)
        self.assertEqual(state,{"active":False,"bridge":"virbr0","mode":"nat"})
        self.assertEqual(len(calls),2)
        self.assertFalse(any("net-start" in c for c in calls))
    def test_start_only_after_explicit_invocation(self):
        calls,runner=self.setup_runner()
        self.assertEqual(start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner),"started")
        self.assertEqual(calls[-1][-2:],["net-start","default"])
    def test_active_network_is_not_restarted(self):
        calls,runner=self.setup_runner(active=True)
        self.assertEqual(start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner),"already-active")
        self.assertEqual(len(calls),2)
    def test_rejects_bridge_or_unmanaged_network(self):
        for mode in ("bridge","route",""):
            calls,runner=self.setup_runner(mode=mode)
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner)
            self.assertFalse(any("net-start" in c for c in calls))
    def test_rejects_remote_uri_and_missing_tool(self):
        with self.assertRaises(ValueError):
            inspect_default_network("qemu+ssh://host/system")
        with self.assertRaises(FileNotFoundError):
            inspect_default_network(finder=lambda n:None)
    def test_start_failure_is_reported(self):
        calls,runner=self.setup_runner(start_rc=1)
        with self.assertRaises(RuntimeError):
            start_default_nat(finder=lambda n:"/usr/bin/virsh",runner=runner)

if __name__=="__main__":unittest.main()
